"""
Helpers shared by the plugin tests: building packages, installing and
enabling plugins over the REST API.
"""

import io
import json
import zipfile

from pathlib import Path
from typing import Any, Dict, Optional

from fastapi.testclient import TestClient


EXAMPLES = Path(__file__).resolve().parents[2] / 'plugins' / 'examples'

API = '/api/v1/plugins'


def manifest(**fields: Any) -> Dict[str, Any]:
    """
    A valid manifest of a plugin with one CSV report format.
    """

    return {
        'sdk':         1,
        'id':          'sample',
        'name':        'Sample',
        'version':     '1.0.0',
        'permissions': ['reports.read'],
        'contributes': {'report_formats': [{'id': 'csv', 'label': 'CSV', 'handler': 'export', 'extension': 'csv', 'media_type': 'text/csv'}]},
        **fields,
    }


SOURCE = '''
def export(request):
    return {'content': 'title\\n' + request['report']['title'] + '\\n'}
'''


def package(spec: Optional[Dict[str, Any]] = None, source: str = SOURCE, extra: Optional[Dict[str, bytes]] = None) -> bytes:
    """
    A plugin zip from a manifest and the entry module's source.
    """

    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('phantom-plugin.json', json.dumps(spec or manifest()))
        archive.writestr('plugin.py', source)

        for name, data in (extra or {}).items():
            archive.writestr(name, data)

    return buffer.getvalue()


def folder_package(folder: Path) -> bytes:
    """
    A plugin zip of a folder, as a developer would make it.
    """

    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(folder.rglob('*')):
            if path.is_file() and '__pycache__' not in path.parts:
                archive.write(path, f'{folder.name}/{path.relative_to(folder).as_posix()}')

    return buffer.getvalue()


def upload(client: TestClient, data: bytes, expect: int = 201) -> Dict[str, Any]:
    """
    Install a package.
    """

    response = client.post(API, files={'file': ('plugin.zip', data, 'application/zip')})

    assert response.status_code == expect, response.text

    return response.json()


def enable(client: TestClient, plugin: Dict[str, Any], expect: int = 200) -> Dict[str, Any]:
    """
    Grant everything the plugin asks for.
    """

    response = client.post(f'{API}/{plugin["plugin_id"]}/enable', json={'permissions': [item['id'] for item in plugin['permissions']]})

    assert response.status_code == expect, response.text

    return response.json()


def installed(client: TestClient, data: bytes) -> Dict[str, Any]:
    """
    Install and enable a package.
    """

    return enable(client, upload(client, data))


def example(client: TestClient, name: str) -> Dict[str, Any]:
    """
    Install and enable one of the example plugins.
    """

    return installed(client, folder_package(EXAMPLES / name))
