"""Tool error types shared by the server tools."""


class ToolInputError(ValueError):
    """Invalid tool input. The message is written by us and safe to show the model."""
