"""
Diagnostics (`GET /system/diagnostics`): every component read for real,
the worst state on top, a stopped worker or a schema behind the code
reported, and agents refused.
"""

from fastapi.testclient import TestClient

from app.services.diagnostics import disk_check, storage_check


DIAGNOSTICS = '/api/v1/system/diagnostics'


def by_id(report: dict) -> dict:
    """
    The checks of a report by id.
    """

    return {check['id']: check for check in report['checks']}


def test_a_healthy_workstation_reports_every_component(client: TestClient) -> None:
    """
    Database, migrations, storage, disk, scans, background tasks and the
    proxy are all reported; a stopped proxy is off, not a failure.
    """

    response = client.get(DIAGNOSTICS)

    assert response.status_code == 200, response.text

    report = response.json()
    checks = by_id(report)

    assert set(checks) == {'database', 'migrations', 'storage', 'disk', 'scans', 'background', 'proxy', 'safety'}
    assert checks['database']['state'] == 'ok' and checks['database']['facts']['dialect'] == client.app.state.container.settings.DATABASE_URL.split(':')[0].split('+')[0]
    assert checks['storage']['state'] == 'ok'
    assert checks['scans']['state'] == 'ok' and checks['scans']['facts']['alive'] == checks['scans']['facts']['workers']
    assert checks['background']['state'] == 'ok'
    assert checks['proxy']['state'] in {'ok', 'off'}
    assert report['version'] and report['python']


def test_a_schema_behind_the_code_fails(client: TestClient) -> None:
    """
    A database whose migration is not the code's head fails the
    migrations check and the whole report.
    """

    container = client.app.state.container

    async def behind() -> None:
        from sqlalchemy import text

        async with container.session_factory() as session:
            await session.execute(text('CREATE TABLE IF NOT EXISTS alembic_version (version_num VARCHAR(32) NOT NULL)'))
            await session.execute(text('DELETE FROM alembic_version'))
            await session.execute(text("INSERT INTO alembic_version VALUES ('0000old')"))
            await session.commit()

    client.portal.call(behind)

    report = client.get(DIAGNOSTICS).json()
    migrations = by_id(report)['migrations']

    assert migrations['state'] == 'fail' and migrations['facts']['current'] == '0000old'
    assert report['state'] == 'fail'


def test_a_stopped_scan_worker_fails(client: TestClient) -> None:
    """
    A worker task that ended is reported, not hidden.
    """

    runner = client.app.state.container.runner
    runner._workers[0].cancel()

    async def settle() -> None:
        import asyncio

        await asyncio.sleep(0.05)

    client.portal.call(settle)

    scans = by_id(client.get(DIAGNOSTICS).json())['scans']

    assert scans['state'] == 'fail' and scans['facts']['alive'] == scans['facts']['workers'] - 1


def test_agents_are_refused(client: TestClient) -> None:
    """
    Diagnostics name local paths; a request through an agent transport is
    refused.
    """

    assert client.get(DIAGNOSTICS, headers={'Authorization': 'Bearer phm_pat_x'}).status_code == 403
    assert client.get(DIAGNOSTICS, headers={'Mcp-Session-Id': 'x'}).status_code == 403


def test_storage_and_disk_checks(tmp_path) -> None:
    """
    A writable root passes and leaves nothing behind; a root that is a file
    fails; the disk is measured.
    """

    assert storage_check(tmp_path).state == 'ok' and list(tmp_path.iterdir()) == []

    blocked = tmp_path / 'file'
    blocked.write_text('x')

    assert storage_check(blocked).state == 'fail'

    disk = disk_check(tmp_path)

    assert disk.state in {'ok', 'warn'} and disk.facts['total_bytes'] > 0
