# Changelog

## 0.2.0 — 2026-12-26
- Security: PA002 messages redact the matched secret instead of echoing it into stdout/CI logs.
- Fix: `scan <directory>` now recursively scans `.yaml/.yml/.json/.md/.txt` files (README already promised this).
- Fix: PA001 recognises the recommended `<user_input>...</user_input>` delimiter (and any tag wrapping a `{{placeholder}}`) as a delimiter.
- Fix: PA005 only fires when user input is mixed into a template without hierarchy; standalone system prompts are no longer flagged.
- Packaging: declare `PyYAML>=6` runtime dependency and `dev` extra; add regression tests (14 → 21).
