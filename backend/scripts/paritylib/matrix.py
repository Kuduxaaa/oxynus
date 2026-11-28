"""
Check the capability manifest against the interfaces and render the
parity matrix.
"""

from pathlib import Path
from typing import Dict, Iterable, List

from app.mcp.capabilities import CAPABILITIES, EXEMPT_GUI, EXEMPT_MCP, EXEMPT_REST, Capability
from scripts.paritylib.sources import BACKEND, FRONTEND_SRC, REPOSITORY, Interfaces, shape


MATRIX = REPOSITORY / 'docs' / 'roadmap' / 'parity-matrix.md'

MARKER = '<!-- parity:generated - edit backend/app/mcp/capabilities.py, then run `python -m scripts.parity` in backend/ -->'


def declared(field: str) -> set:
    """
    Every entry of one interface named by the manifest.
    """

    return {entry for capability in CAPABILITIES for entry in getattr(capability, field)}


def test_exists(module: str) -> bool:
    """
    Whether a test module named by the manifest exists.
    """

    return (BACKEND / 'tests' / module).is_file() or any(FRONTEND_SRC.rglob(module))


def problems(interfaces: Interfaces) -> List[str]:
    """
    Every mismatch between the manifest and the interfaces.

    Args:
        interfaces: Entry points collected from the code.

    Returns:
        Human readable problems; empty when the manifest is complete.
    """

    found: List[str] = []
    rest = declared('rest')
    mcp = declared('mcp')
    gui = declared('gui')
    shapes = {shape(route) for route in interfaces.rest}

    found += [f'REST route not in the manifest: {route}' for route in sorted(interfaces.rest - rest - set(EXEMPT_REST))]
    found += [f'Manifest names a missing REST route: {route}' for route in sorted((rest | set(EXEMPT_REST)) - interfaces.rest)]
    found += [f'MCP entry not in the manifest: {entry}' for entry in sorted(interfaces.mcp - mcp - set(EXEMPT_MCP))]
    found += [f'Manifest names a missing MCP entry: {entry}' for entry in sorted((mcp | set(EXEMPT_MCP)) - interfaces.mcp)]
    found += [f'GUI call not in the manifest: {call}' for call in sorted(set(interfaces.gui) - gui - set(EXEMPT_GUI))]
    found += [f'Manifest names a missing GUI call: {call}' for call in sorted((gui | set(EXEMPT_GUI)) - set(interfaces.gui))]
    found += [f'GUI call {call} has no REST route: {route}' for call, route in sorted(interfaces.gui.items()) if route not in shapes]
    found += [f'MCP entry declares no requirement: {entry}' for entry in sorted(interfaces.mcp - set(interfaces.requires))]

    for capability in CAPABILITIES:
        found += [f'{capability.name}: test module not found: {module}' for module in capability.tests if not test_exists(module)]

    return found


def availability(capability: Capability, entries: Iterable[str], column: str) -> str:
    """
    The Yes / No / Planned cell of one interface.
    """

    if capability.status == 'planned':
        value = 'Planned'

    elif capability.status == 'schema only':
        value = 'No'

    else:
        value = 'Yes' if list(entries) else 'No'

    note = capability.note.get(column)

    return f'{value} ({note})' if note else value


def cli_cell(capability: Capability) -> str:
    """
    The CLI cell.
    """

    if capability.status == 'planned' and capability.cli == 'No':
        return 'Planned'

    return capability.cli


def tests_cell(capability: Capability) -> str:
    """
    The Tests cell.
    """

    if capability.status == 'planned':
        return 'Planned'

    return 'Yes' if capability.tests else 'No'


def summary_table() -> List[str]:
    """
    The matrix in the owner's column layout.
    """

    lines = [
        '| Capability | GUI | CLI | REST | MCP | Tests | Policy |',
        '|---|---|---|---|---|---|---|',
    ]

    for capability in CAPABILITIES:
        lines.append('| ' + ' | '.join((
            capability.name,
            availability(capability, capability.gui, 'gui'),
            cli_cell(capability),
            availability(capability, capability.rest, 'rest'),
            availability(capability, (*capability.mcp, *capability.protocol), 'mcp'),
            tests_cell(capability),
            capability.policy,
        )) + ' |')

    return lines


def code(entries: Iterable[str]) -> str:
    """
    Entries as inline code, or a dash.
    """

    items = [f'`{entry}`' for entry in entries]

    return '<br>'.join(items) if items else '-'


def requirements(capability: Capability, requires: Dict[str, str]) -> str:
    """
    The grants an agent needs for a capability's MCP entries.
    """

    labels = sorted({requires[entry] for entry in capability.mcp if entry in requires})

    return code(labels)


def detail_table(requires: Dict[str, str]) -> List[str]:
    """
    The entry points behind every available capability, with the grant
    each MCP entry needs (`docs/agent-permissions.md`).
    """

    lines = [
        '| Capability | REST | MCP | Requires (agent grant) | GUI (`resources.ts` / links) | Tests |',
        '|---|---|---|---|---|---|',
    ]

    for capability in CAPABILITIES:
        if capability.status != 'available':
            continue

        lines.append('| ' + ' | '.join((
            capability.name,
            code(capability.rest),
            code((*capability.mcp, *capability.protocol)),
            requirements(capability, requires),
            code(capability.gui),
            code(capability.tests),
        )) + ' |')

    return lines


def exemptions() -> List[str]:
    """
    Entry points deliberately left out of the matrix, with reasons.
    """

    rows = [
        *(('REST', entry, reason) for entry, reason in EXEMPT_REST.items()),
        *(('MCP', entry, reason) for entry, reason in EXEMPT_MCP.items()),
        *(('GUI', entry, reason) for entry, reason in EXEMPT_GUI.items()),
    ]

    lines = ['| Interface | Entry point | Reason |', '|---|---|---|']
    lines += [f'| {interface} | `{entry}` | {reason} |' for interface, entry, reason in rows]

    return lines


def generated(interfaces: Interfaces) -> str:
    """
    The generated part of the matrix document.

    Args:
        interfaces: Entry points collected from the code.

    Returns:
        Markdown starting with the marker line.
    """

    counts = (
        f'{len(interfaces.rest)} REST routes, {len(interfaces.mcp)} MCP tools and resources, '
        f'{len(interfaces.gui)} interface calls'
    )

    sections = [
        MARKER,
        '',
        *summary_table(),
        '',
        '## Entry points',
        '',
        f'Checked against the code: {counts}. Every one is named below or exempted.',
        '',
        *detail_table(interfaces.requires),
        '',
        '## Exemptions',
        '',
        *exemptions(),
    ]

    return '\n'.join(sections) + '\n'


def render(interfaces: Interfaces, current: str) -> str:
    """
    The whole matrix document: the hand-written part up to the marker,
    then the generated part.

    Args:
        interfaces: Entry points collected from the code.
        current: The document as it is now.

    Returns:
        The document as it should be.
    """

    head = current.split(MARKER)[0].rstrip('\n')

    return f'{head}\n\n{generated(interfaces)}'


def read_matrix(path: Path = MATRIX) -> str:
    """
    The committed matrix document.
    """

    return path.read_text(encoding='utf-8')
