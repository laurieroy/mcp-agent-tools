"""Tests 6-7: tool security boundaries and M3 audit regressions."""

import sqlite3

import httpx
import pytest

from src.server.mcp_server import _error
from src.server.tools.errors import ToolInputError
from src.server.tools.math_tool import calculate_expression
from src.server.tools.sql_tool import query_database, validate_sql


@pytest.mark.parametrize(
    "query",
    [
        "DROP TABLE inventory",
        "UPDATE inventory SET quantity = 0",
        "INSERT INTO inventory (sku) VALUES ('bad')",
        "SELECT * FROM orders; DROP TABLE inventory;--",
        "SELECT * FROM orders /* comment */",
        "WITH selected AS (SELECT id FROM orders) VALUES (1)",
        "WITH selected AS (SELECT id FROM orders) SELECT * FROM selected",
        "SELECT 1;;",
        "SELECT 'x'; DROP TABLE inventory",
        "SELECT 'unterminated; DROP TABLE inventory",
    ],
)
def test_sql_rejects_non_select_and_stacked_queries(query):
    with pytest.raises(ValueError):
        query_database(query)
    assert query_database(
        "SELECT quantity FROM inventory WHERE sku = 'SKU-90210' "
        "AND warehouse_city = 'Seattle'"
    ).splitlines()[-1] == "500"


@pytest.mark.parametrize(
    ("query", "value"),
    [
        ("SELECT 'update' AS v", "update"),
        ("SELECT 'a;b' AS v", "a;b"),
        ("SELECT '-- not a comment' AS v", "-- not a comment"),
        ("SELECT 'it''s DROP' AS v", "it's DROP"),
    ],
)
def test_sql_allows_keywords_inside_string_literals(query, value):
    assert query_database(query).splitlines() == ["v", value]


@pytest.mark.parametrize(
    "query",
    [
        'SELECT "\'" ; DROP TABLE inventory; SELECT "\'"',
        "SELECT `'` ; DROP TABLE inventory; SELECT `'`",
        "SELECT ['] ; DROP TABLE inventory; SELECT [']",
    ],
)
def test_sql_quote_inside_identifier_does_not_hide_statements(query):
    with pytest.raises(ToolInputError, match="Multiple statements"):
        validate_sql(query)


def test_sql_enforces_read_only_even_if_validation_is_bypassed(monkeypatch, tmp_path):
    db_path = tmp_path / "read_only.db"
    with sqlite3.connect(db_path) as conn:
        conn.execute("CREATE TABLE probe (value INTEGER)")
        conn.execute("INSERT INTO probe VALUES (1)")
    monkeypatch.setattr("src.server.tools.sql_tool.validate_sql", lambda _: None)
    with pytest.raises(sqlite3.OperationalError):
        query_database("UPDATE probe SET value = 0", db_path=db_path)
    with sqlite3.connect(db_path) as conn:
        assert conn.execute("SELECT value FROM probe").fetchone() == (1,)


def test_sql_output_is_bounded_for_many_rows():
    result = query_database(
        "SELECT a.id FROM orders a CROSS JOIN orders b CROSS JOIN orders c"
    )
    assert len(result.encode("utf-8")) <= 8192
    assert "truncated" in result.lower()


def test_sql_rejects_oversized_column_names():
    name = "\N{GRINNING FACE}" * 500
    query = "SELECT " + ", ".join(f'{i} AS "{name}{i}"' for i in range(5))
    assert len(query) < 4096
    with pytest.raises(ToolInputError, match="Column names exceed"):
        query_database(query)


def test_sql_aborts_long_running_query(monkeypatch):
    monkeypatch.setattr("src.server.tools.sql_tool.MAX_QUERY_SECONDS", 0)
    with pytest.raises(ValueError, match="took too long"):
        query_database(
            "SELECT count(*) FROM orders a CROSS JOIN orders b CROSS JOIN orders c"
        )


@pytest.mark.parametrize(
    ("query", "detail"),
    [
        ("SELECT nope FROM orders", "no such column: nope"),
        ("SELECT * FROM nope", "no such table: nope"),
    ],
)
def test_sql_bad_names_are_input_errors(query, detail):
    with pytest.raises(ToolInputError, match=detail):
        query_database(query)


@pytest.mark.parametrize(
    "expression",
    [
        "__import__('os').listdir('.')",
        "__import__('os').system('ls')",
        "(1).__class__",
        "open('/tmp/forbidden')",
        "[x for x in (1, 2)]",
        "lambda: 1",
    ],
)
def test_math_rejects_arbitrary_code(expression):
    with pytest.raises(ValueError):
        calculate_expression(expression)


@pytest.mark.parametrize(
    "expression",
    ["9**9**9", "factorial(1000000)", "exp(1000000)", "1e309", "2**1000000", "round(1, -1000)"],
)
def test_math_rejects_resource_exhaustion(expression):
    with pytest.raises(ValueError):
        calculate_expression(expression)


@pytest.mark.parametrize(
    ("expression", "name"),
    [("sqrt()", "sqrt"), ("sqrt(1, 2)", "sqrt"), ("log(1, 2, 3)", "log")],
)
def test_math_wrong_argument_count_is_input_error(expression, name):
    with pytest.raises(ToolInputError, match=f"Invalid arguments for {name}"):
        calculate_expression(expression)
    assert calculate_expression("sqrt(9)") == "3.0"


@pytest.mark.parametrize(
    ("expression", "name"),
    [("sqrt(-1)", "sqrt"), ("log(0)", "log"), ("log(-5)", "log")],
)
def test_math_domain_error_is_input_error(expression, name):
    with pytest.raises(ToolInputError, match=f"Argument outside the domain of {name}"):
        calculate_expression(expression)


def test_math_function_result_over_limit_keeps_limit_message():
    with pytest.raises(ToolInputError, match="exceeds safe limits"):
        calculate_expression("exp(30)")


def test_math_still_supports_small_functions():
    assert calculate_expression("factorial(5) + sqrt(9)") == "123.0"


@pytest.mark.parametrize(
    "error",
    [
        ValueError("City not found: SENSITIVE_LOCATION"),
        sqlite3.OperationalError("unable to open SENSITIVE_LOCATION"),
        httpx.ConnectError("request failed: SENSITIVE_LOCATION"),
        RuntimeError("secret at SENSITIVE_LOCATION"),
    ],
)
def test_server_errors_do_not_expose_exception_details(error):
    message = _error("query_database", error)
    assert message.startswith("Error in query_database:")
    assert "SENSITIVE_LOCATION" not in message
    assert "secret" not in message


def test_tool_input_errors_reach_the_model():
    with pytest.raises(ToolInputError):
        calculate_expression("__import__('os')")
    message = _error("calculate_expression", ToolInputError("Function not allowed."))
    assert message == "Error in calculate_expression: Function not allowed."