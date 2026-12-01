"""
Running a plugin handler in its own process.

Each call starts `child.py` with the same Python as Phantom, isolated
(`-I`: no user site packages, no PYTHON* variables; `-S`: no installed
packages at all, only the standard library, the SDK and the plugin's own
files), in an empty working
folder, with a minimal environment that carries no Phantom setting, key
or token. The call has a time limit and an output limit; on Linux and
macOS the process also gets CPU and memory limits. A crash, a timeout, a
reply that is not JSON or a handler error all end as `PluginFailure`,
never as an error inside Phantom.

What this does not do: the process runs as the same operating system
user and can open files and network connections that user can. That is
why installing a plugin asks for consent and shows its source digest
(`docs/plugins/security.md`).
"""

import asyncio
import json
import os
import subprocess
import sys
import tempfile

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional


CHILD = Path(__file__).with_name('child.py')
SDK = Path(__file__).with_name('sdk')
TIMEOUT_SECONDS = 20.0
MAX_REPLY = 32 * 1_048_576
MEMORY_LIMIT = 1024 * 1_048_576
KEPT_ENVIRONMENT = ('PATH', 'SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP', 'LANG', 'LC_ALL')


class PluginFailure(RuntimeError):
    """
    A handler call did not produce a usable reply; the message says why.
    """


@dataclass(frozen=True)
class Call:
    """
    One handler call.

    Attributes:
        folder: The installed plugin's folder.
        entry: Entry file name.
        handler: Function name.
        input: JSON-ready input.
    """

    folder: Path
    entry: str
    handler: str
    input: Dict[str, Any]


def _environment(workdir: str) -> Dict[str, str]:
    """
    The child's environment: only what Python needs to start.
    """

    environment = {name: os.environ[name] for name in KEPT_ENVIRONMENT if name in os.environ}
    environment.update(HOME=workdir, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', PHANTOM_PLUGIN='1')

    return environment


def _limits() -> None:
    """
    CPU and memory limits for the child (POSIX only).
    """

    import resource

    resource.setrlimit(resource.RLIMIT_CPU, (int(TIMEOUT_SECONDS) + 5, int(TIMEOUT_SECONDS) + 5))

    try:
        resource.setrlimit(resource.RLIMIT_AS, (MEMORY_LIMIT, MEMORY_LIMIT))

    except (ValueError, OSError):
        pass


async def _read(stream: asyncio.StreamReader, limit: int) -> bytes:
    """
    Read a pipe to its end, keeping at most `limit + 1` bytes; the rest is
    read and dropped so the child never blocks on a full pipe.
    """

    kept = bytearray()

    while chunk := await stream.read(65536):
        if len(kept) <= limit:
            kept.extend(chunk[:limit + 1 - len(kept)])

    return bytes(kept)


async def _exchange(argv: list, request: bytes, workdir: str, timeout: float) -> tuple:
    """
    Run the child with asyncio pipes.
    """

    process = await asyncio.create_subprocess_exec(
        *argv,
        stdin      = asyncio.subprocess.PIPE,
        stdout     = asyncio.subprocess.PIPE,
        stderr     = asyncio.subprocess.PIPE,
        cwd        = workdir,
        env        = _environment(workdir),
        preexec_fn = _limits if os.name == 'posix' else None,
    )

    async def talk() -> tuple:
        """
        Send the request, read both pipes, wait for the exit.
        """

        process.stdin.write(request)
        await process.stdin.drain()
        process.stdin.close()

        stdout, stderr = await asyncio.gather(_read(process.stdout, MAX_REPLY), _read(process.stderr, 65536))

        return await process.wait(), stdout, stderr

    try:
        return await asyncio.wait_for(talk(), timeout)

    except (asyncio.TimeoutError, ConnectionError) as error:
        if process.returncode is None:
            process.kill()
            await process.wait()

        if isinstance(error, asyncio.TimeoutError):
            raise PluginFailure(f'the plugin did not answer within {timeout:g} seconds') from error

        raise PluginFailure('the plugin closed its input before reading the request') from error


def _exchange_blocking(argv: list, request: bytes, workdir: str, timeout: float) -> tuple:
    """
    Run the child with blocking pipes, for event loops without subprocess
    support (the Windows selector loop). The reply limit is checked after
    the call; the time limit is the same.
    """

    try:
        done = subprocess.run(argv, input=request, capture_output=True, cwd=workdir, env=_environment(workdir), timeout=timeout)

    except subprocess.TimeoutExpired as error:
        raise PluginFailure(f'the plugin did not answer within {timeout:g} seconds') from error

    return done.returncode, done.stdout[:MAX_REPLY + 1], done.stderr[-65536:]


async def run(call: Call, timeout: Optional[float] = None) -> Any:
    """
    Run a handler and return its result.

    Raises:
        PluginFailure: Timeout, crash, oversized or malformed reply, or an
            error raised by the handler.
    """

    timeout = timeout or TIMEOUT_SECONDS
    request = json.dumps({'entry': call.entry, 'handler': call.handler, 'input': call.input}).encode('utf-8')
    argv = [sys.executable, '-I', '-S', str(CHILD), str(call.folder.resolve()), str(SDK.resolve())]

    with tempfile.TemporaryDirectory(prefix='phantom-plugin-') as workdir:
        try:
            code, stdout, stderr = await _exchange(argv, request, workdir, timeout)

        except NotImplementedError:
            code, stdout, stderr = await asyncio.to_thread(_exchange_blocking, argv, request, workdir, timeout)

    return _result(code, stdout, stderr)


def _result(code: Optional[int], stdout: bytes, stderr: bytes) -> Any:
    """
    The handler's result from the child's reply.
    """

    if len(stdout) > MAX_REPLY:
        raise PluginFailure(f'the reply is larger than {MAX_REPLY // 1_048_576} MiB')

    if not stdout:
        detail = stderr.decode('utf-8', 'replace').strip().splitlines()[-1:] or [f'exit code {code}']

        raise PluginFailure(f'the plugin stopped without answering: {detail[0][:300]}')

    try:
        reply = json.loads(stdout)

    except ValueError as error:
        raise PluginFailure('the plugin answered with something that is not JSON') from error

    if not isinstance(reply, dict) or not reply.get('ok'):
        raise PluginFailure(str(reply.get('error') if isinstance(reply, dict) else 'malformed reply')[:600])

    return reply.get('result')
