"""
Capability manifest entries of bug bounty programs (`docs/guides/programs.md`).
"""

from app.mcp.capabilities import Capability


BOUNTY = (
    Capability(
        name   = 'Bounty accounts and program directory',
        rest   = (
            'GET /bounty/accounts',
            'POST /bounty/accounts',
            'PATCH /bounty/accounts/{account_id}',
            'POST /bounty/accounts/{account_id}/check',
            'POST /bounty/accounts/{account_id}/sync',
            'DELETE /bounty/accounts/{account_id}',
            'GET /bounty/inbox',
            'POST /bounty/inbox/seen',
            'GET /bounty/programs',
            'GET /bounty/directory',
            'GET /bounty/programs/{program_id}',
            'PATCH /bounty/programs/{program_id}',
            'GET /bounty/programs/{program_id}/snapshots',
            'POST /bounty/programs/{program_id}/refresh',
            'POST /bounty/programs/{program_id}/snapshots/{snapshot_id}/adopt',
            'POST /bounty/programs/{program_id}/vault',
            'POST /bounty/accounts/{account_id}/reports/sync',
            'GET /bounty/reports',
            'PUT /bounty/findings/{vault_id}/{finding_id}/report',
        ),
        gui    = (
            'bountyApi.accounts', 'bountyApi.connect', 'bountyApi.updateAccount', 'bountyApi.check', 'bountyApi.sync', 'bountyApi.disconnect',
            'bountyApi.programs', 'bountyApi.directory', 'bountyApi.program', 'bountyApi.updateProgram', 'bountyApi.snapshots', 'bountyApi.refresh', 'bountyApi.adopt', 'bountyApi.createVault', 'bountyApi.inbox', 'bountyApi.markSeen', 'bountyApi.syncReports', 'bountyApi.reports', 'bountyApi.linkReport',
        ),
        tests  = ('test_bounty_programs.py', 'test_bounty_hackerone.py', 'test_bounty_schedule.py', 'test_bounty_reports.py', 'test_bounty_directory.py'),
        policy = 'User only; refused for agents and MCP; read-only provider calls; tokens encrypted and never returned',
        notes  = (
            ('mcp', 'deliberately absent: account credentials, scope adoption and vault creation are decisions for the user'),
            ('gui', 'Programs page: accounts with status and check, directory with filters, program detail with policy, scope snapshots and differences, adopt and create vault with confirmation'),
        ),
    ),
)
