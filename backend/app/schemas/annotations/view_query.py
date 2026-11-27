"""
Versioned queries of saved views, one schema per module and version.

A view stores `{"v": <version>, ...}`. The backend validates the query of
its module on every write and evaluates it on every read, so a stale or
foreign client cannot store a query the server does not understand. An
unknown version is refused, never guessed.
"""

from typing import Annotated, Any, Dict, List, Literal, Optional

from pydantic import Field, StringConstraints, ValidationError, field_validator

from app.core.annotations.limits import MAX_QUERY_HOSTS, MAX_QUERY_METHODS, MAX_QUERY_TAGS, MAX_SEARCH_LENGTH
from app.core.exceptions import InvalidValueError
from app.models import ViewModule
from app.schemas.annotations.fields import ObjectId
from app.schemas.common import Schema


Method = Annotated[str, StringConstraints(min_length=1, max_length=16, pattern=r'^[A-Za-z]+$')]

Host = Annotated[str, StringConstraints(min_length=1, max_length=255)]

StatusClass = Annotated[int, Field(ge=1, le=5)]


class HistoryQuery(Schema):
    """
    Version 1 of a history view: the filter bar of HTTP history.

    Every field that is set must hold; inside a list, any value matches.
    """

    v:              Literal[1] = 1
    methods:        List[Method] = Field(default_factory=list, max_length=MAX_QUERY_METHODS)
    status_classes: List[StatusClass] = Field(default_factory=list, max_length=5)
    hosts:          List[Host] = Field(default_factory=list, max_length=MAX_QUERY_HOSTS)
    in_scope:       Optional[bool] = None
    search:         Optional[Annotated[str, StringConstraints(max_length=MAX_SEARCH_LENGTH)]] = None
    tag_ids:        List[ObjectId] = Field(default_factory=list, max_length=MAX_QUERY_TAGS)
    bookmarked:     Optional[bool] = None

    @field_validator('methods')
    @classmethod
    def _methods(cls, values: List[str]) -> List[str]:
        """
        Upper-case methods without repeats.
        """

        return list(dict.fromkeys(value.upper() for value in values))

    @field_validator('hosts')
    @classmethod
    def _hosts(cls, values: List[str]) -> List[str]:
        """
        Lower-case hosts without repeats.
        """

        return list(dict.fromkeys(value.lower() for value in values))

    @field_validator('status_classes', 'tag_ids')
    @classmethod
    def _unique(cls, values: List[int]) -> List[int]:
        """
        Drop repeats.
        """

        return list(dict.fromkeys(values))

    @field_validator('search')
    @classmethod
    def _search(cls, value: Optional[str]) -> Optional[str]:
        """
        An empty search means none.
        """

        return value or None


QUERY_VERSIONS: Dict[ViewModule, Dict[int, type]] = {
    ViewModule.HISTORY: {1: HistoryQuery},
}
"""
The query schema of each module, by version.
"""


def parse_view_query(module: ViewModule, raw: Any) -> Schema:
    """
    Validate and normalise the query of a view.

    Args:
        module: The view's module.
        raw: The query as sent.

    Returns:
        The parsed query.

    Raises:
        InvalidValueError: The query is not an object, its version is
            missing or unknown, or a field is invalid.
    """

    versions = QUERY_VERSIONS[module]

    if not isinstance(raw, dict):
        raise InvalidValueError('A view query must be an object', details={'field': 'query'})

    version = raw.get('v')

    if not isinstance(version, int) or isinstance(version, bool) or version not in versions:
        raise InvalidValueError(
            f'Unsupported {module.value} view query version {version!r}',
            details = {'field': 'query.v', 'supported': sorted(versions)},
        )

    try:
        return versions[version].model_validate(raw)

    except ValidationError as error:
        problems = [
            {'field': '.'.join(['query', *(str(part) for part in item['loc'])]), 'message': item['msg']}
            for item in error.errors(include_url=False, include_context=False, include_input=False)
        ]

        raise InvalidValueError('Invalid view query', details=problems) from error
