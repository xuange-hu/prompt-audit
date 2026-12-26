"""Template model: a system prompt template, normalized from YAML/JSON/Markdown."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


class TemplateError(ValueError):
    """Raised when a template file cannot be parsed or is malformed."""


@dataclass
class Template:
    path: str = ""
    system: str = ""
    user: str = ""
    metadata: dict = field(default_factory=dict)
    raw: dict = field(default_factory=dict)

    @property
    def text(self) -> str:
        return f"{self.system}\n{self.user}".strip()

    @property
    def has_delimiter(self) -> bool:
        """True when user input is enclosed in an explicit XML-like container.

        Covers the tags suggested by the PA001 fix hint (``<user_input>``),
        classic context wrappers (``<doc>``/``<context>``/``<data>``) and any
        other tag that wraps a ``{{placeholder}}``.
        """
        t = self.text
        if re.search(r"<(?:doc|context|data)[^>]*>.*?</(?:doc|context|data)>", t, re.S | re.I):
            return True
        return bool(re.search(
            r"<(?P<tag>[A-Za-z][\w:-]*)(?:\s[^>]*)?>[^<]*\{\{[^}]+\}\}[^<]*</(?P=tag)>",
            t, re.S | re.I,
        ))

    @property
    def has_hierarchy(self) -> bool:
        return (bool(self.system.strip()) and bool(self.user.strip())
                or "{{system}}" in self.text or "{{user}}" in self.text)

    @property
    def has_user_input_placeholder(self) -> bool:
        return bool(re.search(r"\{\{[^}]*user[^}]*\}\}|<<USER>>|\$user", self.text, re.I))


def _extract_from_mapping(data: dict) -> Template:
    system = str(data.get("system") or data.get("prompt") or "")
    user = str(data.get("user") or data.get("user_template") or "")
    meta = {k: v for k, v in data.items() if k not in ("system", "prompt", "user", "user_template")}
    return Template(system=system, user=user, metadata=meta, raw=data)


def _extract_from_markdown(text: str) -> Template:
    """Markdown: `## system` / `## user` sections, or a single block."""
    def section(name: str) -> str:
        m = re.search(rf"^##[ \t]*{name}[ \t]*\n(.*?)(?=^##[ \t]|\Z)", text, re.S | re.M | re.I)
        return m.group(1).strip() if m else ""

    system = section("system")
    user = section("user")
    if not system and not user:
        system = text.strip()
    return Template(system=system, user=user)


def load(path: str | Path) -> Template:
    p = Path(path)
    if not p.exists():
        raise TemplateError(f"no such file: {p}")
    try:
        text = p.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise TemplateError(f"unreadable: {exc}") from exc
    except UnicodeDecodeError as exc:
        raise TemplateError(f"not valid UTF-8: {exc}") from exc
    stripped = text.lstrip()
    if p.suffix.lower() in {".md", ".txt"} or re.search(r"^##[ \t]+\S", text, re.M):
        t = _extract_from_markdown(text)
        t.path = str(p)
        return t
    if stripped.startswith("{") or stripped.startswith("["):
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise TemplateError(f"malformed JSON: {exc}") from exc
        if not isinstance(data, dict):
            raise TemplateError("template root must be a mapping")
        t = _extract_from_mapping(data)
        t.path = str(p)
        return t
    try:
        import yaml  # type: ignore

        data = yaml.safe_load(text)
        if isinstance(data, dict):
            t = _extract_from_mapping(data)
            t.path = str(p)
            return t
        if data is None:
            t = _extract_from_markdown(text)
            t.path = str(p)
            return t
        raise TemplateError("template YAML root must be a mapping")
    except ImportError:
        t = _extract_from_markdown(text)
        t.path = str(p)
        return t
    except Exception as exc:
        raise TemplateError(f"malformed YAML: {exc}") from exc
