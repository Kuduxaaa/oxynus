"""
Opaque cursors for paging through a collection in order.

Items are ordered by (position, id). A cursor names the last item of a
page and the index of the next one, so the next page is one range scan
on the ordering index and line numbers need no count over earlier rows.
"""

import base64
import binascii

from dataclasses import dataclass

from app.core.exceptions import InvalidValueError


@dataclass(frozen=True)
class Cursor:
    """
    Where the next page starts.

    Attributes:
        position: Ordering key of the last item returned.
        id: Id of the last item returned.
        index: Zero-based index of the first item of the next page.
    """

    position: int
    id:       int
    index:    int

    def encode(self) -> str:
        """
        The cursor as an opaque URL-safe token.
        """

        raw = f'{self.position}:{self.id}:{self.index}'.encode('ascii')

        return base64.urlsafe_b64encode(raw).decode('ascii').rstrip('=')

    @classmethod
    def decode(cls, token: str) -> 'Cursor':
        """
        Read a token produced by `encode`.

        Args:
            token: Opaque cursor.

        Returns:
            The cursor.

        Raises:
            InvalidValueError: The token is not a cursor.
        """

        try:
            raw = base64.urlsafe_b64decode(token + '=' * (-len(token) % 4)).decode('ascii')
            position, identifier, index = (int(part) for part in raw.split(':'))

        except (binascii.Error, UnicodeDecodeError, ValueError):
            raise InvalidValueError('The cursor is not valid', details={'field': 'cursor'})

        if identifier < 1 or index < 0:
            raise InvalidValueError('The cursor is not valid', details={'field': 'cursor'})

        return cls(position, identifier, index)
