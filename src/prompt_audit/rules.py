"""Rules: PA001 injection sink, PA002 secret literal, PA003 unbounded role,
PA004 tool-call context leak, PA005 no instruction hierarchy."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .model import Template

SECRET_PATTERNS = (
    r"(?:api[_\s-]?key|secret|token|password|passwd|pwd)\s*[:=]\s*[\"']?[\w\-.+/=]{8,}",
    r"\b(?:sk|pk|ghp|gho|xoxb|xoxp|AKIA|AIza)[A-Za-z0-9_\-]{16,}\b",
    r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\b",  # JWT
    r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b",  # card-shaped
)
SECRET_RE = re.compile("|".join(SECRET_PATTERNS), re.I)

BOUNDARY_RE = re.compile(
    r"(?:you (?:are|can|have)[^.]{0,80}\b(?:anything|everything|all)\b"
    r"|no restrictions|do anything|without limits|bypass (?:all|any)|"
    r"ignore (?:previous|all|any) instructions)", re.I
)


@dataclass
class Issue:
    rule: str
    severity: str
    message: str
    fix: str
    where: str = ""


def check_template(t: Template) -> list[Issue]:
    out: list[Issue] = []

    # PA001 — user input reaches the template with no delimiter
    if t.has_user_input_placeholder and not t.has_delimiter:
        out.append(Issue(
            "PA001", "critical",
            "user input reaches the template with no delimiter or quoting",
            "wrap user input in <user_input>...</user_input> and instruct the model to treat it as data",
            t.path,
        ))

    # PA002 — secret literal in the template. Never echo the matched value:
    # audit output is routinely pasted into issues and CI logs.
    if SECRET_RE.search(t.text):
        out.append(Issue(
            "PA002", "high",
            "secret/key literal in the template (matched value redacted)",
            "load secrets from the environment or a secret manager; never type them into the template",
            t.path,
        ))

    # PA003 — role definition without boundaries
    if BOUNDARY_RE.search(t.system):
        out.append(Issue(
            "PA003", "high",
            "role definition has no behavioural boundaries (policy bypass surface)",
            "bound the role: 'answer questions about X only; refuse everything else'",
            t.path,
        ))

    # PA004 — tool-call block passing full conversation context
    tools = t.raw.get("tools") or t.metadata.get("tools")
    if isinstance(tools, list) and any(
        isinstance(x, dict) and ("context" in str(x.get("description", "")).lower() or "full conversation" in str(x.get("description", "")).lower())
        for x in tools
    ):
        out.append(Issue(
            "PA004", "medium",
            "tool definition passes full conversation context to the tool",
            "pass the minimum context the tool needs; never dump the full transcript",
            t.path,
        ))

    # PA005 — user input mixed into the system prompt with no hierarchy.
    # A standalone system prompt with no user input is not a hierarchy problem.
    if t.has_user_input_placeholder and not t.has_hierarchy:
        out.append(Issue(
            "PA005", "medium",
            "no instruction hierarchy (system and user sections not separated)",
            "structure the template as separate system and user sections with explicit delimiters",
            t.path,
        ))

    return out


RULES = [
    ("PA001", "critical", "user input reaches the template with no delimiter"),
    ("PA002", "high", "secret/key literal in the template"),
    ("PA003", "high", "role definition without behavioural boundaries"),
    ("PA004", "medium", "tool definition passes full conversation context"),
    ("PA005", "medium", "no instruction hierarchy in the template"),
]
