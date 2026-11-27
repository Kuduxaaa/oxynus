"""
Value transformations that can fail: decoding base64 and hex to UTF-8
text, and percent-encoding every byte. Used by the processing steps
(`app.core.intruder.processing`).
"""

import base64
import binascii


class ProcessingError(ValueError):
    """
    Raised when a value cannot be processed.
    """


def decoded_text(data: bytes, op: str) -> str:
    """
    Decoded bytes as UTF-8 text.

    Raises:
        ProcessingError: The bytes are not UTF-8.
    """

    try:
        return data.decode('utf-8')

    except UnicodeDecodeError as error:
        raise ProcessingError(f'{op}: the decoded bytes are not UTF-8 text') from error


def base64_decode(value: str) -> str:
    """
    Decode standard base64.
    """

    try:
        data = base64.b64decode(value, validate=True)

    except (binascii.Error, ValueError) as error:
        raise ProcessingError('base64_decode: the value is not valid base64') from error

    return decoded_text(data, 'base64_decode')


def hex_decode(value: str) -> str:
    """
    Decode hex.
    """

    try:
        data = bytes.fromhex(value)

    except ValueError as error:
        raise ProcessingError('hex_decode: the value is not valid hex') from error

    return decoded_text(data, 'hex_decode')


def url_encode_all(value: str) -> str:
    """
    Percent-encode every byte.
    """

    return ''.join(f'%{byte:02X}' for byte in value.encode('utf-8'))
