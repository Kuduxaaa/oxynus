"""
Access token sign-in (`docs/reference/access.md`).
"""

from pydantic import Field

from app.schemas.common import ReadSchema, Schema


class SignIn(Schema):
    token: str = Field(min_length=1, max_length=512)


class AccessSession(ReadSchema):
    """
    Attributes:
        required: The workstation has an access token configured.
        signed_in: This browser holds a valid session (always true when
            no token is required).
    """

    required:  bool
    signed_in: bool
