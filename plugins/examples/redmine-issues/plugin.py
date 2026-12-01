"""
Redmine issues: a reviewed finding becomes an issue in the project set
as the tracker's project (its identifier, for example `security`).

`build` returns the documented `POST /issues.json` request; Phantom adds
the API key as `X-Redmine-API-Key` and sends it. `parse` reads the new
issue's id. The severity picks Redmine's default priorities (Low, Normal,
High, Urgent, Immediate have ids 1 to 5 in a fresh installation).
"""

import phantom_plugin as sdk


PRIORITIES = {'info': 1, 'low': 1, 'medium': 2, 'high': 3, 'critical': 4}


def build(request: sdk.AdapterRequest) -> sdk.AdapterCall:
    """
    The request that creates the issue.
    """

    ticket = request['ticket']

    return {
        'method': 'POST',
        'path':   '/issues.json',
        'json':   {'issue': {
            'project_id':  request['config']['project'],
            'subject':     ticket['title'][:255],
            'description': ticket['body'],
            'priority_id': PRIORITIES.get(ticket['severity'], 2),
        }},
    }


def parse(answer: sdk.AdapterAnswer) -> sdk.AdapterIssue:
    """
    The created issue's key and address.
    """

    number = answer['json']['issue']['id']

    return {'key': f'#{number}', 'url': f"{answer['config']['base_url'].rstrip('/')}/issues/{number}"}
