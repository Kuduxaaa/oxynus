"""
Published data about a CVE (`docs/guides/findings.md`, "CVE
enrichment"): NVD's CVSS metrics, FIRST's EPSS score and CISA's Known
Exploited Vulnerabilities catalog. Pure functions that build the
requests and read the answers; the service sends them and caches the
result per CVE.
"""

import json
import re

from typing import Any, Dict, Optional
from urllib.parse import quote


CVE = re.compile(r'^CVE-\d{4}-\d{4,}$')

NVD_URL = 'https://services.nvd.nist.gov/rest/json/cves/2.0?cveId={cve}'

EPSS_URL = 'https://api.first.org/data/v1/epss?cve={cve}'

KEV_URL = 'https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json'


def normal_cve(value: Optional[str]) -> Optional[str]:
    """
    An upper-cased CVE id, or None when the value is not one.
    """

    text = (value or '').strip().upper()

    return text if CVE.match(text) else None


def nvd_url(cve: str) -> str:
    return NVD_URL.format(cve=quote(cve))


def epss_url(cve: str) -> str:
    return EPSS_URL.format(cve=quote(cve))


def metric(metrics: Dict[str, Any], key: str) -> Optional[Dict[str, Any]]:
    """
    The primary (else first) metric of one CVSS version.
    """

    entries = [entry for entry in metrics.get(key) or [] if isinstance(entry, dict)]
    entry = next((item for item in entries if item.get('type') == 'Primary'), entries[0] if entries else None)

    if entry is None:
        return None

    data = entry.get('cvssData') or {}

    return {
        'score':    data.get('baseScore'),
        'vector':   data.get('vectorString'),
        'severity': data.get('baseSeverity') or entry.get('baseSeverity'),
        'source':   entry.get('source'),
    }


def read_nvd(body: str, cve: str) -> Optional[Dict[str, Any]]:
    """
    NVD's metrics, publication date and English description of `cve`, or
    None when NVD does not know it.
    """

    data = json.loads(body or '{}')

    for item in data.get('vulnerabilities') or []:
        record = (item or {}).get('cve') or {}

        if str(record.get('id') or '').upper() != cve:
            continue

        metrics = record.get('metrics') or {}
        description = next((entry.get('value') for entry in record.get('descriptions') or [] if entry.get('lang') == 'en'), None)

        return {
            'cvss_v40':    metric(metrics, 'cvssMetricV40'),
            'cvss_v31':    metric(metrics, 'cvssMetricV31') or metric(metrics, 'cvssMetricV30'),
            'published':   record.get('published'),
            'status':      record.get('vulnStatus'),
            'description': (description or '')[:2000] or None,
        }

    return None


def read_epss(body: str, cve: str) -> Optional[Dict[str, Any]]:
    """
    The EPSS probability and percentile of `cve`, or None.
    """

    data = json.loads(body or '{}')

    for row in data.get('data') or []:
        if str((row or {}).get('cve') or '').upper() == cve:
            try:
                return {'score': float(row['epss']), 'percentile': float(row['percentile']), 'date': row.get('date')}
            except (KeyError, TypeError, ValueError):
                return None

    return None


def read_kev(catalog: Dict[str, Any], cve: str) -> Optional[Dict[str, Any]]:
    """
    The catalog entry of `cve` when CISA lists it as exploited, or None.
    """

    for entry in catalog.get('vulnerabilities') or []:
        if str((entry or {}).get('cveID') or '').upper() == cve:
            return {
                'date_added':    entry.get('dateAdded'),
                'due_date':      entry.get('dueDate'),
                'ransomware':    entry.get('knownRansomwareCampaignUse'),
                'vendor':        entry.get('vendorProject'),
                'product':       entry.get('product'),
                'name':          entry.get('vulnerabilityName'),
                'action':        entry.get('requiredAction'),
            }

    return None
