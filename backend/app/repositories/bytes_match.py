"""
A byte-substring test that works on SQLite and PostgreSQL.

SQLite's LIKE does not match inside BLOBs, and PostgreSQL has no
`instr`; `ContainsBytes` compiles to `instr(column, :needle) > 0` on
SQLite and `position(:needle in column) > 0` on PostgreSQL.
"""

from typing import Any

from sqlalchemy import Boolean, ColumnElement, LargeBinary, literal
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.sql.expression import FunctionElement


class ContainsBytes(FunctionElement):
    """
    Whether a binary column contains a byte string.
    """

    type = Boolean()
    inherit_cache = True
    name = 'contains_bytes'


@compiles(ContainsBytes)
def _default(element: ContainsBytes, compiler: Any, **kw: Any) -> str:
    column, needle = list(element.clauses)

    return f'instr({compiler.process(column, **kw)}, {compiler.process(needle, **kw)}) > 0'


@compiles(ContainsBytes, 'postgresql')
def _postgresql(element: ContainsBytes, compiler: Any, **kw: Any) -> str:
    column, needle = list(element.clauses)

    return f'position({compiler.process(needle, **kw)} in {compiler.process(column, **kw)}) > 0'


def contains_bytes(column: Any, needle: bytes) -> ColumnElement:
    """
    `column` contains `needle`.
    """

    return ContainsBytes(column, literal(needle, LargeBinary()))
