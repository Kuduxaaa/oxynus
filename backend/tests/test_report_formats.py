"""
Per-platform reporting: each platform's state is read into an outcome
for counting (unknown states stay `other`, never folded into another),
drafts follow the platform's own sections, and the submission page is
the platform's.
"""

from app.core.bounty.report_formats import category, submit_url, template


def test_states_are_read_per_platform() -> None:
    assert category('hackerone', 'needs-more-info') == 'open'
    assert category('hackerone', 'not-applicable') == 'not_accepted'
    assert category('bugcrowd', 'unresolved') == 'accepted'
    assert category('bugcrowd', 'out_of_scope') == 'not_accepted'
    assert category('bugcrowd', 'Duplicate (of #12)') == 'duplicate'
    assert category('hackerone', 'brand-new-state') == 'other'


def test_templates_and_submission_pages() -> None:
    assert [heading for _, heading in template('hackerone')] == ['Summary', 'Steps To Reproduce', 'Supporting Material/References', 'Impact']
    assert [key for key, _ in template('bugcrowd')] == ['summary', 'steps', 'evidence', 'impact']
    assert template('manual')[-1] == ('evidence', 'Evidence')
    assert submit_url('hackerone', 'acme', 'https://hackerone.com/acme') == 'https://hackerone.com/acme/reports/new'
    assert submit_url('bugcrowd', 'e1', 'https://bugcrowd.com/engagements/acme') == 'https://bugcrowd.com/engagements/acme'
