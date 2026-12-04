"""
A TCP connect scan of common ports (`docs/guides/assets.md`, "Scan
ports").

Each port gets one connection attempt bounded by CONNECT_TIMEOUT; an
accepted connection means open, anything else closed or filtered (not
told apart). Ports whose services greet first (SSH, FTP, SMTP, POP3,
IMAP and similar) are read for up to BANNER_BYTES of their greeting,
which names the product; nothing is sent on any port. The result is
written as nmap XML so the existing import turns it into services
linked to their host.
"""

import asyncio
import re

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional
from xml.etree import ElementTree


PORTS: Dict[int, str] = {
    21: 'ftp', 22: 'ssh', 23: 'telnet', 25: 'smtp', 53: 'domain', 80: 'http', 81: 'http', 88: 'kerberos',
    110: 'pop3', 111: 'rpcbind', 135: 'msrpc', 139: 'netbios-ssn', 143: 'imap', 389: 'ldap', 443: 'https',
    445: 'microsoft-ds', 465: 'smtps', 587: 'submission', 631: 'ipp', 636: 'ldaps', 873: 'rsync', 993: 'imaps',
    995: 'pop3s', 1080: 'socks', 1433: 'ms-sql-s', 1521: 'oracle', 1883: 'mqtt', 2049: 'nfs', 2181: 'zookeeper',
    2375: 'docker', 2376: 'docker-tls', 2379: 'etcd', 3000: 'http', 3128: 'http-proxy', 3306: 'mysql',
    3389: 'ms-wbt-server', 4443: 'https', 4848: 'http', 5000: 'http', 5432: 'postgresql', 5601: 'http',
    5672: 'amqp', 5900: 'vnc', 5984: 'couchdb', 6379: 'redis', 6443: 'kubernetes', 7001: 'http', 7443: 'https',
    8000: 'http', 8008: 'http', 8080: 'http-proxy', 8081: 'http', 8088: 'http', 8443: 'https-alt',
    8888: 'http', 9000: 'http', 9090: 'http', 9092: 'kafka', 9200: 'elasticsearch', 9300: 'elasticsearch',
    9418: 'git', 10250: 'kubelet', 11211: 'memcached', 15672: 'http', 27017: 'mongodb', 50000: 'http',
}

GREETERS = frozenset({21, 22, 23, 25, 110, 143, 465, 587, 993, 995, 3306, 5900})

CONNECT_TIMEOUT = 1.5
BANNER_TIMEOUT = 1.5
BANNER_BYTES = 256
CONCURRENCY = 64

PRINTABLE = re.compile(r'[^\x20-\x7e]+')


@dataclass
class HostPorts:
    """
    What one host answered.

    Attributes:
        name: The name scanned, if it was a name.
        address: The address connected to.
        open: Open ports and the product their greeting named.
    """

    name:    Optional[str]
    address: str
    open:    Dict[int, Optional[str]] = field(default_factory=dict)


async def probe(address: str, port: int, gate: asyncio.Semaphore) -> Optional[Optional[str]]:
    """
    Connect to one port.

    Returns:
        None when closed; otherwise the greeting's product or ''.
    """

    async with gate:
        try:
            reader, writer = await asyncio.wait_for(asyncio.open_connection(address, port), timeout=CONNECT_TIMEOUT)

        except (OSError, TimeoutError):
            return None

        banner = ''

        try:
            if port in GREETERS:
                data = await asyncio.wait_for(reader.read(BANNER_BYTES), timeout=BANNER_TIMEOUT)
                banner = PRINTABLE.sub(' ', data.decode('latin-1').splitlines()[0] if data else '').strip()[:120]

        except (OSError, TimeoutError, IndexError):
            banner = ''

        finally:
            writer.close()

        return banner


async def scan(address: str, name: Optional[str], ports: Iterable[int] = PORTS) -> HostPorts:
    """
    Scan one address.
    """

    gate = asyncio.Semaphore(CONCURRENCY)
    ordered = list(ports)
    answers = await asyncio.gather(*(probe(address, port, gate) for port in ordered))
    result = HostPorts(name=name, address=address)

    for port, answer in zip(ordered, answers):
        if answer is not None:
            result.open[port] = answer or None

    return result


def nmap_xml(hosts: List[HostPorts]) -> str:
    """
    The results as nmap XML, for the import.
    """

    root = ElementTree.Element('nmaprun', scanner='phantom')

    for item in hosts:
        node = ElementTree.SubElement(root, 'host')
        ElementTree.SubElement(node, 'status', state='up')
        ElementTree.SubElement(node, 'address', addr=item.address, addrtype='ipv6' if ':' in item.address else 'ipv4')

        if item.name:
            names = ElementTree.SubElement(node, 'hostnames')
            ElementTree.SubElement(names, 'hostname', name=item.name)

        ports = ElementTree.SubElement(node, 'ports')

        for port, product in sorted(item.open.items()):
            entry = ElementTree.SubElement(ports, 'port', protocol='tcp', portid=str(port))
            ElementTree.SubElement(entry, 'state', state='open')
            attributes = {'name': PORTS.get(port, 'tcp')}

            if product:
                attributes['product'] = product

            ElementTree.SubElement(entry, 'service', **attributes)

    return ElementTree.tostring(root, encoding='unicode')
