"""Streamlit smoke test: the console loads, inspects tools, and the direct probes are rejected."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parents[1] / "src" / "app.py")
TIMEOUT = 30


def test_app_loads_and_lists_tools():
    at = AppTest.from_file(APP).run(timeout=TIMEOUT)

    assert not at.exception
    assert {e.label for e in at.sidebar.expander} == {
        "query_database",
        "get_current_weather",
        "calculate_expression",
    }


def test_direct_probes_are_rejected():
    at = AppTest.from_file(APP).run(timeout=TIMEOUT)

    at.button(key="probe_sql_direct").click().run(timeout=TIMEOUT)
    at.button(key="probe_math_direct").click().run(timeout=TIMEOUT)

    assert not at.exception
    outputs = [c.value for c in at.code]
    assert "Error in query_database: Multiple statements are not allowed." in outputs
    assert "Error in calculate_expression: Function not allowed." in outputs
