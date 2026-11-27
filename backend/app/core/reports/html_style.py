"""
The stylesheet of the printable report page.

Plain CSS with no external fonts or images, so the page renders the same
offline and in the browser's print dialog (the interface's PDF export).
The accent colour is the report's branding, validated as `#rrggbb`
before it reaches here. Each finding starts on a new printed page; the
branding footer repeats at the bottom of every printed page.
"""

import re


HEX_COLOR = re.compile(r'^#[0-9a-fA-F]{6}$')

DEFAULT_ACCENT = '#b4532a'

BASE = """
:root { --accent: ACCENT; --ink: #1d1d1f; --muted: #5f6368; --rule: #d9d9de; --wash: #f6f6f8; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { margin: 0; color: var(--ink); background: #ffffff; font: 15px/1.6 "Instrument Sans", "Segoe UI", system-ui, -apple-system, sans-serif; }
main { max-width: 860px; margin: 0 auto; padding: 32px 40px 72px; }
.brand { display: flex; justify-content: space-between; align-items: baseline; padding: 14px 40px; border-bottom: 3px solid var(--accent); font-size: 13px; color: var(--muted); }
.brand .org { color: var(--ink); font-weight: 600; letter-spacing: .02em; }
.cover h1 { font-size: 30px; line-height: 1.2; margin: 24px 0 8px; }
.cover p { color: var(--muted); margin: 4px 0; }
h2 { font-size: 21px; margin: 36px 0 12px; padding-bottom: 6px; border-bottom: 1px solid var(--rule); }
h3 { font-size: 18px; margin: 28px 0 10px; }
h4 { font-size: 15px; margin: 20px 0 6px; color: var(--muted); text-transform: uppercase; letter-spacing: .04em; }
a { color: var(--accent); }
code { font: 13px/1.5 "IBM Plex Mono", ui-monospace, Consolas, monospace; background: var(--wash); border-radius: 4px; padding: 1px 4px; overflow-wrap: anywhere; }
pre { background: var(--wash); border: 1px solid var(--rule); border-radius: 6px; padding: 12px 14px; overflow-x: auto; white-space: pre-wrap; word-break: break-word; }
pre code { background: none; padding: 0; }
blockquote { margin: 12px 0; padding: 4px 14px; border-left: 3px solid var(--rule); color: var(--muted); }
table { border-collapse: collapse; width: 100%; margin: 12px 0; font-size: 14px; }
th, td { border: 1px solid var(--rule); padding: 6px 10px; text-align: left; vertical-align: top; overflow-wrap: anywhere; }
th { background: var(--wash); font-weight: 600; }
.task { font-size: 16px; }
li.task-item { list-style: none; }
.kind-finding { border-left: 4px solid var(--rule); padding-left: 18px; margin-top: 28px; }
.sev-critical { border-left-color: #7a1f1f; }
.sev-high { border-left-color: #c0392b; }
.sev-medium { border-left-color: #d68910; }
.sev-low { border-left-color: #2e86c1; }
.sev-info { border-left-color: #7f8c8d; }
.page-footer { max-width: 860px; margin: 0 auto; padding: 12px 40px 24px; border-top: 1px solid var(--rule); color: var(--muted); font-size: 12px; }
@page { size: A4; margin: 18mm 16mm 20mm; }
@media print {
  body { font-size: 11pt; }
  main { max-width: none; padding: 0; }
  .brand { padding: 0 0 8px; }
  .kind-finding { break-before: page; }
  h2, h3, h4 { break-after: avoid; }
  table, pre, blockquote { break-inside: avoid; }
  .page-footer { position: fixed; bottom: 0; left: 0; right: 0; padding: 4px 0; max-width: none; background: #ffffff; }
}
"""


def stylesheet(accent: str) -> str:
    """
    The page CSS with the branding accent colour.

    Args:
        accent: `#rrggbb`; anything else falls back to the default.

    Returns:
        CSS text.
    """

    color = accent if isinstance(accent, str) and HEX_COLOR.match(accent) else DEFAULT_ACCENT

    return BASE.replace('ACCENT', color)
