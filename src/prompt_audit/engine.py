"""Engine: run the rule set over one or more prompt templates."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .model import Template, TemplateError, load
from .rules import check_template


@dataclass
class Report:
    source: str
    issues: list = field(default_factory=list)
    errors: list = field(default_factory=list)


def scan_file(path: str):
    try:
        t = load(path)
    except TemplateError as exc:
        return Report(source=str(path), errors=[str(exc)])
    return Report(source=str(path), issues=check_template(t))


TEMPLATE_SUFFIXES = {".yaml", ".yml", ".json", ".md", ".txt"}


def _expand(path: str) -> list[str] | None:
    """Return template files for a directory, or None for a plain file path."""
    p = Path(path)
    if not p.is_dir():
        return None
    return [str(f) for f in sorted(p.rglob("*"))
            if f.is_file() and f.suffix.lower() in TEMPLATE_SUFFIXES]


def scan_paths(paths: list[str]) -> list[Report]:
    reports: list[Report] = []
    for path in paths:
        files = _expand(path)
        if files is None:
            reports.append(scan_file(path))
        elif not files:
            reports.append(Report(source=str(path), errors=["no template files found in directory"]))
        else:
            reports.extend(scan_file(f) for f in files)
    return reports


def summary_line(report: Report) -> str:
    if report.errors:
        return f"{report.source}: parse error: {report.errors[0]}"
    sev = {}
    for i in report.issues:
        sev[i.severity] = sev.get(i.severity, 0) + 1
    parts = [f"{v} {k}" for k, v in sorted(sev.items(), reverse=True)]
    body = ", ".join(parts) if parts else "no findings"
    return f"{report.source}: {len(report.issues)} findings ({body})"


SEV_RANK = {"critical": 4, "high": 3, "medium": 2, "low": 1, "info": 0}


def exit_code(report: Report, fail_on: str = "high") -> int:
    if report.errors:
        return 2
    worst = max((SEV_RANK.get(i.severity, 0) for i in report.issues), default=0)
    threshold = {"critical": 4, "high": 3, "medium": 2, "low": 1, "info": 0, "none": -1, "error": 3}[fail_on]
    return 1 if worst >= threshold else 0
