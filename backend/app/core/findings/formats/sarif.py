"""
SARIF 2.1.0 for findings.

Export: one run with Phantom as the tool. Each distinct source (the
signature, or the title for findings recorded by hand) is a rule; each
finding is a result with `ruleId`, `level` from the severity, the title
as the message, the affected URL as the location and the Phantom fields
(id, target, severity, status, CVSS, CWE, CVE, parameter) in
`properties`.

Import reads results from every run: the title from the message (else
the rule's short description), severity from `properties.severity` or
`properties.security-severity` (a CVSS-like number) or the level, the
URL from the first location, CWE from the properties or a rule tag such
as `external/cwe/cwe-79`.
"""

import re

from typing import Any, Dict, List, Optional

from app.core.findings.formats.columns import normal_cwe


SCHEMA = 'https://json.schemastore.org/sarif-2.1.0.json'

LEVEL = {'critical': 'error', 'high': 'error', 'medium': 'warning', 'low': 'note', 'info': 'note'}

FROM_LEVEL = {'error': 'high', 'warning': 'medium', 'note': 'low', 'none': 'info'}


def rule_id(record: Dict[str, Any]) -> str:
    source = record.get('signature') or record.get('title') or 'finding'

    return re.sub(r'[^A-Za-z0-9._-]+', '-', str(source)).strip('-')[:120] or 'finding'


def to_sarif(records: List[Dict[str, Any]], version: str) -> Dict[str, Any]:
    rules: Dict[str, Dict[str, Any]] = {}
    results = []

    for record in records:
        rule = rule_id(record)

        if rule not in rules:
            tags = [f'external/cwe/{record["cwe_id"].lower()}'] if record.get('cwe_id') else []
            rules[rule] = {'id': rule, 'shortDescription': {'text': record.get('title') or rule}, 'properties': {'tags': tags}}

        result: Dict[str, Any] = {
            'ruleId':     rule,
            'level':      LEVEL.get(str(record.get('severity')), 'note'),
            'message':    {'text': record.get('title') or rule},
            'properties': {name: record.get(name) for name in ('id', 'target', 'severity', 'status', 'cvss_score', 'cvss_vector', 'cwe_id', 'cve_id', 'affected_parameter', 'assignee') if record.get(name) not in (None, '')},
        }

        if record.get('affected_url'):
            result['locations'] = [{'physicalLocation': {'artifactLocation': {'uri': record['affected_url']}}}]

        if record.get('description'):
            result['message']['markdown'] = f'**{result["message"]["text"]}**\n\n{record["description"]}'

        results.append(result)

    return {
        '$schema': SCHEMA,
        'version': '2.1.0',
        'runs':    [{'tool': {'driver': {'name': 'Phantom', 'version': version, 'rules': list(rules.values())}}, 'results': results}],
    }


def severity_of(result: Dict[str, Any]) -> str:
    properties = result.get('properties') or {}
    named = str(properties.get('severity') or '').lower()

    if named in LEVEL:
        return named

    try:
        score = float(properties.get('security-severity'))
    except (TypeError, ValueError):
        score = None

    if score is not None:
        return 'critical' if score >= 9 else 'high' if score >= 7 else 'medium' if score >= 4 else 'low' if score > 0 else 'info'

    return FROM_LEVEL.get(str(result.get('level') or 'warning'), 'medium')


def cwe_of(result: Dict[str, Any], rule: Optional[Dict[str, Any]]) -> Optional[str]:
    properties = result.get('properties') or {}

    if properties.get('cwe_id'):
        return normal_cwe(properties['cwe_id'])

    for tag in ((rule or {}).get('properties') or {}).get('tags') or []:
        match = re.search(r'(?i)cwe[-/]?(\d+)', str(tag))

        if match:
            return f'CWE-{match.group(1)}'

    return None


def from_sarif(document: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Flat finding rows from every result of every run.

    Raises:
        ValueError: Not a SARIF log.
    """

    if not isinstance(document, dict) or not isinstance(document.get('runs'), list):
        raise ValueError('Not a SARIF log: expected "runs"')

    rows = []

    for run in document['runs']:
        driver = ((run or {}).get('tool') or {}).get('driver') or {}
        rules = {rule.get('id'): rule for rule in driver.get('rules') or [] if isinstance(rule, dict)}

        for result in (run or {}).get('results') or []:
            if not isinstance(result, dict):
                rows.append({})
                continue

            rule = rules.get(result.get('ruleId'))
            properties = result.get('properties') or {}
            message = result.get('message') or {}
            locations = result.get('locations') or [{}]
            uri = (((locations[0] or {}).get('physicalLocation') or {}).get('artifactLocation') or {}).get('uri')
            title = message.get('text') or ((rule or {}).get('shortDescription') or {}).get('text') or result.get('ruleId')

            row = {
                'title':              title,
                'severity':           severity_of(result),
                'affected_url':       uri,
                'cwe_id':             cwe_of(result, rule),
                'target':             properties.get('target'),
                'status':             properties.get('status'),
                'cvss_score':         properties.get('cvss_score'),
                'cvss_vector':        properties.get('cvss_vector'),
                'cve_id':             properties.get('cve_id'),
                'affected_parameter': properties.get('affected_parameter'),
                'assignee':           properties.get('assignee'),
                'description':        f'Imported from {driver.get("name") or "a SARIF tool"}, rule {result.get("ruleId") or "unnamed"}.',
            }

            rows.append({name: value for name, value in row.items() if value not in (None, '')})

    return rows
