# Contributing

Thanks for looking at prompt-audit.

## Dev setup

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
```

## Adding a rule

1. Add the rule to `src/prompt_audit/rules.py` with an ID, severity, and a
   fix text — every finding ships with a fix.
2. Add a test that shows the finding firing and one that shows it staying
   silent on clean input.
3. Keep the rule set small: a rule that fires on half the templates is a
   false-positive generator, not a rule.

## Before you push

- `python -m pytest -q` is green.
- README example output matches what the tool actually prints today.
