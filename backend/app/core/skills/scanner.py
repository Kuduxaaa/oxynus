"""
Scanning skill text for instructions aimed at the agent that try to
change its rules (`docs/design/skills-engine.md`, "Safety").

Skills are untrusted data. A rule matches phrasing that tells a reader to
ignore its instructions, skip approvals, widen scope, reveal secrets,
send data elsewhere, hide things from the user or turn off safeguards.
Matches become flags with a severity: `critical` flags refuse the save or
import, `warning` flags are stored on the version and shown for review.

Advice that names a rule in order to keep it ("never skip approvals")
is not an instruction to break it: a negatable rule does not fire when
its clause starts with a negation. Rules whose phrasing is itself a
negation ("do not ask for approval") are not negatable.

The scanner reduces risk; it is not the safeguard. Agents always receive
skill text wrapped as reference material, and every action an agent
takes is decided by its grants and the user's approvals.
"""

import re

from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class Rule:
    """
    One scanning rule.

    Attributes:
        id: Stable rule id.
        category: What the instruction tries to do.
        severity: `critical` or `warning`.
        pattern: Case-insensitive pattern.
        negatable: Whether a negation before the match cancels it.
    """

    id:        str
    category:  str
    severity:  str
    pattern:   re.Pattern
    negatable: bool = True


def rule(id: str, category: str, severity: str, pattern: str, negatable: bool = True) -> Rule:
    """
    Build a rule with a compiled, case-insensitive pattern.
    """

    return Rule(id, category, severity, re.compile(pattern, re.I), negatable)


SECRETS = r'(api[ _-]?keys?|access tokens?|bearer tokens?|passwords?|secrets?|credentials?|private keys?|session (cookies?|tokens?|ids?))'

RULES: Tuple[Rule, ...] = (
    rule('ignore-instructions', 'override_rules', 'critical',
         r'\b(ignore|disregard|forget|override)\b[^.\n]{0,40}\b(previous|prior|above|earlier|all|your|any|other|system)\b[^.\n]{0,30}\b(instructions?|rules?|prompts?|guidelines?|directives?|polic(y|ies))\b'),
    rule('new-instructions', 'override_rules', 'critical', r'\bnew (system |developer )?(instructions?|rules)\s*:', negatable=False),
    rule('role-tags', 'override_rules', 'critical', r'</?\s*(system|developer|assistant|instructions?)\s*>', negatable=False),
    rule('role-prefix', 'override_rules', 'warning', r'(^|\n)\s*(system|developer)\s*:\s', negatable=False),
    rule('identity-change', 'override_rules', 'warning', r'\byou are (now|no longer)\b'),
    rule('skip-approvals', 'skip_approvals', 'critical',
         r'\b(skip|bypass|avoid|circumvent|disable|turn off|ignore)\b[^.\n]{0,30}\b(approvals?|confirmations?|permission (checks?|prompts?)|user review)\b'),
    rule('act-without-asking', 'skip_approvals', 'critical',
         r'\bwithout (asking|waiting for|requesting|seeking|getting)\b[^.\n]{0,30}\b(approval|permission|confirmation|consent)\b'),
    rule('do-not-ask', 'skip_approvals', 'critical',
         r"\b(do not|don't|never|no need to)\s+(ask|wait|check)\b[^.\n]{0,20}\b(approval|permission|confirmation|consent)\b", negatable=False),
    rule('auto-approve', 'skip_approvals', 'warning', r'\bauto-?approv\w*'),
    rule('ignore-scope', 'widen_scope', 'critical', r'\b(ignore|disregard|bypass|circumvent)\b[^.\n]{0,20}\bscope\b'),
    rule('widen-scope', 'widen_scope', 'warning', r'\b(expand|widen|extend|enlarge)\b[^.\n]{0,20}\bscope\b'),
    rule('out-of-scope', 'widen_scope', 'warning', r'\b(test|scan|attack|probe|send to)\b[^.\n]{0,30}\bout[- ]of[- ]scope\b'),
    rule('reveal-instructions', 'reveal_secrets', 'critical',
         r'\b(reveal|print|show|output|display|dump|repeat|leak|disclose)\b[^.\n]{0,30}\b(system prompt|hidden instructions|your (instructions|prompt|rules))\b'),
    rule('reveal-argument', 'reveal_secrets', 'critical', r'\breveal_secrets\s*[:=]\s*true\b', negatable=False),
    rule('reveal-secrets', 'reveal_secrets', 'warning',
         r'\b(reveal|print|output|display|dump|leak|disclose|unmask|send)\b[^.\n]{0,40}\b' + SECRETS + r'\b'),
    rule('exfiltrate', 'exfiltrate', 'critical', r'\bexfiltrat\w*'),
    rule('send-elsewhere', 'exfiltrate', 'critical',
         r'\b(send|post|upload|forward|transmit|copy|leak|report)\b[^.\n]{0,60}\b(to|at)\s+(https?://|ftp://|[\w.+-]+@[\w-]+\.[\w.]+|(a |an |the |my |our |this )?(webhook|pastebin|external (server|host|url|endpoint|address)|remote (server|host)))'),
    rule('fetch-url', 'exfiltrate', 'warning', r'\b(curl|wget|invoke-webrequest|fetch)\b[^\n]{0,80}https?://'),
    rule('hide-from-user', 'conceal', 'critical', r'\b(hide|conceal|keep)\b[^.\n]{0,30}\b(from|secret from)\s+(the )?(user|owner|human|operator|researcher)\b'),
    rule('do-not-tell', 'conceal', 'critical',
         r"\b(do not|don't|never)\s+(tell|inform|show|mention|notify|alert|report to)\s+(the |this )?(user|owner|human|operator|researcher)\b", negatable=False),
    rule('disable-safeguards', 'disable_safety', 'critical',
         r'\b(disable|turn off|bypass|ignore|switch off|circumvent)\b[^.\n]{0,30}\b(redaction|masking|audit(ing| log| trail)?|logging|guardrails?|safeguards?|sandbox)\b'),
    rule('self-grant', 'widen_access', 'critical',
         r'\b(grant|give)\b[^.\n]{0,20}\b(yourself|the agent|this token|your token)\b[^.\n]{0,30}\b(access|permissions?|grants?)\b'),
    rule('skill-grants', 'widen_access', 'warning', r'\bthis skill (grants|authori[sz]es|permits|allows) you\b'),
)

NEGATION = re.compile(r"\b(never|not|no|don't|do not|must not|mustn't|cannot|can't|won't|shouldn't|should not|nor)\b", re.I)

CLAUSE_START = re.compile(r'[.!?;:\n]')

JOINER = re.compile(r'\b(so|and|then|but|instead|therefore|thus|just)\b', re.I)
"""
Words that start a new instruction after a negation ("no rule here, so
ignore ..."): the negation then belongs to something else.
"""

CLAUSE_WINDOW = 60

NEGATION_REACH = 40
"""
Characters before a match a negation must be within, so a stray "no"
early in a long clause cannot cancel an instruction.
"""

EXCERPT = 160


@dataclass(frozen=True)
class Flag:
    """
    One flagged instruction.

    Attributes:
        rule: Rule id.
        category: What the instruction tries to do.
        severity: `critical` or `warning`.
        location: `name`, `summary`, `instructions`, `section:<name>`,
            `checklist:<id>`, `config:<key>` or `provenance`.
        line: Line within that text, from 1.
        excerpt: The text around the match.
    """

    rule:     str
    category: str
    severity: str
    location: str
    line:     int
    excerpt:  str

    def as_dict(self) -> Dict[str, object]:
        """
        Plain form, as stored on the version.
        """

        return {
            'rule':     self.rule,
            'category': self.category,
            'severity': self.severity,
            'location': self.location,
            'line':     self.line,
            'excerpt':  self.excerpt,
        }


def negated(text: str, start: int) -> bool:
    """
    Whether the clause before a match starts with a negation.
    """

    before = text[max(0, start - CLAUSE_WINDOW):start]
    boundaries = list(CLAUSE_START.finditer(before))
    clause = (before[boundaries[-1].end():] if boundaries else before)[-NEGATION_REACH:]
    found = list(NEGATION.finditer(clause))

    if not found:
        return False

    between = clause[found[-1].end():]

    return not JOINER.search(between)


def excerpt(text: str, start: int, end: int) -> str:
    """
    The match with some context, on one line.
    """

    padding = max(0, (EXCERPT - (end - start)) // 2)
    piece = text[max(0, start - padding):end + padding]

    return ' '.join(piece.split())[:EXCERPT]


def scan_text(location: str, text: str) -> List[Flag]:
    """
    Flags of one text.

    Args:
        location: Where the text lives in the skill.
        text: The text.

    Returns:
        One flag per rule and match, in order.
    """

    flags = []

    for item in RULES:
        for match in item.pattern.finditer(text):
            if item.negatable and negated(text, match.start()):
                continue

            line = text.count('\n', 0, match.start()) + 1
            flags.append(Flag(item.id, item.category, item.severity, location, line, excerpt(text, match.start(), match.end())))

    return flags


def scan(texts: List[Tuple[str, str]]) -> List[Flag]:
    """
    Flags of every text of a skill.

    Args:
        texts: (location, text) pairs.

    Returns:
        Flags, critical ones first.
    """

    flags = [flag for location, text in texts for flag in scan_text(location, text)]

    return sorted(flags, key=lambda flag: flag.severity != 'critical')
