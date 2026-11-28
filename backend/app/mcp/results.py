"""
How MCP results and errors are serialised.

Tools return compact JSON text. Domain errors are not raised to the SDK;
they become an `isError` result carrying the same body as the REST API:

    {"error": {"code": "...", "message": "...", "details": ...}}
"""

import json

from typing import Any

from mcp.types import CallToolResult, TextContent
from pydantic import BaseModel, ValidationError

from app.api.errors import error_body


def jsonable(value: Any) -> Any:
    """
    Convert schemas and containers of schemas into JSON-compatible data.

    Args:
        value: Tool result.

    Returns:
        Plain JSON-compatible data.
    """

    if isinstance(value, BaseModel):
        return value.model_dump(mode='json')

    if isinstance(value, dict):
        return {key: jsonable(item) for key, item in value.items()}

    if isinstance(value, (list, tuple)):
        return [jsonable(item) for item in value]

    return value


def encode(value: Any) -> str:
    """
    Serialise a tool result as compact JSON.

    Args:
        value: Tool result.

    Returns:
        JSON text without insignificant whitespace.
    """

    return json.dumps(jsonable(value), separators=(',', ':'), ensure_ascii=False, default=str)


def failure(code: str, message: str, details: Any = None) -> CallToolResult:
    """
    Build an error result with the REST API error body.

    Args:
        code: Machine-readable code.
        message: Human readable message.
        details: Optional structured context.

    Returns:
        CallToolResult flagged as an error.
    """

    return CallToolResult(
        content  = [TextContent(type='text', text=encode(error_body(code, message, details)))],
        is_error = True,
    )


def validation_details(error: ValidationError) -> list:
    """
    Describe a validation error without echoing the rejected input.

    Args:
        error: Pydantic validation error.

    Returns:
        List of {field, message} entries.
    """

    return [
        {'field': '.'.join(str(part) for part in item['loc']), 'message': item['msg']}
        for item in error.errors(include_url=False, include_context=False, include_input=False)
    ]
