"""
Signature schemas.
"""

from typing import Annotated, Any, Dict, List, Optional

from pydantic import StringConstraints

from app.models import SignatureSource
from app.schemas.common import ReadSchema, Schema, UTCDateTime


TemplateText = Annotated[str, StringConstraints(min_length=1, max_length=500_000)]


class SignatureCreate(Schema):
    """
    Payload for creating a user signature from YAML.
    """

    template: TemplateText


class SignatureUpdate(Schema):
    """
    Payload for editing a signature; omitted fields are left unchanged.
    """

    template:  Optional[TemplateText] = None
    is_active: Optional[bool] = None


class SignatureValidate(Schema):
    """
    Payload for validating YAML without saving it.
    """

    template: TemplateText


class ValidationReport(ReadSchema):
    """
    Result of parsing and validating a template with the backend engine.
    """

    valid:    bool
    errors:   List[str]
    metadata: Dict[str, Any] = {}


class SignatureRead(ReadSchema):
    """
    Signature summary as returned in lists.
    """

    id:              int
    signature_id:    str
    name:            str
    severity:        str
    category:        Optional[str] = None
    tags:            List[str] = []
    version:         str
    author:          Optional[str] = None
    description:     Optional[str] = None
    is_active:       bool
    source:          SignatureSource
    execution_count: int = 0
    success_count:   int = 0
    updated_at:      Optional[UTCDateTime] = None


class SignatureDetail(SignatureRead):
    """
    Signature including its YAML template and parsed structure.
    """

    template:   str
    matchers:   List[Dict[str, Any]] = []
    extractors: List[Dict[str, Any]] = []
    references: List[str] = []


class SignatureRevisionRead(ReadSchema):
    """
    A kept template: version, SHA-256, where it came from (`user` edit or
    `builtin` update), who replaced it and when.
    """

    id:           int
    signature_pk: int
    version:      Optional[str] = None
    template:     str
    checksum:     str
    source:       str
    actor:        str
    created_at:   Optional[UTCDateTime] = None
