"""
The built-in list of subdomain labels tried by Find subdomains: names
that are common across organisations (environments, services, regions
and infrastructure). Phantom's own list.
"""

from typing import Tuple


WORDS: Tuple[str, ...] = (
    'www', 'api', 'app', 'apps', 'admin', 'administrator', 'portal', 'dashboard', 'console', 'panel',
    'dev', 'develop', 'development', 'test', 'testing', 'qa', 'uat', 'stage', 'staging', 'preprod',
    'prod', 'production', 'demo', 'sandbox', 'beta', 'alpha', 'preview', 'next', 'canary', 'old',
    'new', 'legacy', 'v1', 'v2', 'v3', 'api-v1', 'api-v2', 'api2', 'api3', 'internal',
    'intranet', 'extranet', 'corp', 'office', 'remote', 'vpn', 'gateway', 'gw', 'proxy', 'edge',
    'cdn', 'static', 'assets', 'media', 'img', 'images', 'files', 'upload', 'uploads', 'download',
    'downloads', 'docs', 'doc', 'developer', 'developers', 'help', 'support', 'status', 'blog', 'news',
    'shop', 'store', 'pay', 'payment', 'payments', 'billing', 'checkout', 'cart', 'account', 'accounts',
    'auth', 'login', 'sso', 'id', 'identity', 'oauth', 'idp', 'accounts-api', 'secure', 'signin',
    'mail', 'email', 'smtp', 'imap', 'pop', 'mx', 'webmail', 'exchange', 'autodiscover', 'owa',
    'ns', 'ns1', 'ns2', 'dns', 'ftp', 'sftp', 'ssh', 'git', 'gitlab', 'github',
    'jenkins', 'ci', 'cd', 'build', 'builds', 'deploy', 'artifactory', 'nexus', 'registry', 'docker',
    'k8s', 'kube', 'kubernetes', 'grafana', 'prometheus', 'kibana', 'elastic', 'elasticsearch', 'logs', 'log',
    'monitor', 'monitoring', 'metrics', 'sentry', 'jira', 'confluence', 'wiki', 'kb', 'crm', 'erp',
    'hr', 'partners', 'partner', 'vendor', 'vendors', 'b2b', 'b2c', 'mobile', 'm', 'ios',
    'android', 'web', 'www2', 'www3', 'site', 'home', 'my', 'me', 'user', 'users',
    'customer', 'customers', 'client', 'clients', 'search', 'graphql', 'gql', 'rest', 'ws', 'socket',
    'realtime', 'push', 'notify', 'notifications', 'events', 'webhook', 'webhooks', 'hooks', 'callback', 'track',
    'tracking', 'analytics', 'stats', 'report', 'reports', 'data', 'db', 'database', 'mysql', 'postgres',
    'redis', 'mongo', 'cache', 'queue', 'mq', 'kafka', 'rabbit', 'backup', 'backups', 'archive',
    'storage', 's3', 'bucket', 'cloud', 'aws', 'azure', 'gcp', 'origin', 'lb', 'loadbalancer',
    'eu', 'us', 'uk', 'de', 'fr', 'asia', 'ap', 'east', 'west', 'north',
    'south', 'global', 'int', 'ext', 'private', 'public', 'external', 'partners-api', 'open', 'opendata',
)
