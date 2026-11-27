"""
Regenerate or check the feature parity matrix.

Run from the backend directory:

    python -m scripts.parity            rewrite docs/roadmap/parity-matrix.md
    python -m scripts.parity --check    exit 1 if it is stale or incomplete

The matrix is generated from `app/mcp/capabilities.py`, checked against
the live REST route table, the MCP registry and the interface's API calls.
"""

import argparse
import sys

from scripts.paritylib.matrix import MATRIX, problems, read_matrix, render
from scripts.paritylib.sources import collect


def main() -> int:
    """
    Check the manifest, then write or verify the matrix.

    Returns:
        Process exit code.
    """

    parser = argparse.ArgumentParser(description='Generate the GUI / CLI / REST / MCP parity matrix.')
    parser.add_argument('--check', action='store_true', help='fail instead of writing when the matrix is stale')

    options = parser.parse_args()
    interfaces, _settings = collect()
    issues = problems(interfaces)

    for issue in issues:
        print(f'parity: {issue}', file=sys.stderr)

    if issues:
        return 1

    current = read_matrix()
    expected = render(interfaces, current)

    if options.check:
        if current != expected:
            print(f'parity: {MATRIX} is stale; run python -m scripts.parity', file=sys.stderr)

            return 1

        return 0

    MATRIX.write_text(expected, encoding='utf-8', newline='\n')
    print(f'parity: wrote {MATRIX}')

    return 0


if __name__ == '__main__':
    sys.exit(main())
