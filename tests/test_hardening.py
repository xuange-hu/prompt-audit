import json
from pathlib import Path

from prompt_audit.cli import main
from prompt_audit.engine import scan_file, scan_paths
from prompt_audit.model import load
from prompt_audit.rules import check_template


def _write(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


def test_secret_value_is_never_echoed(tmp_path, capsys):
    secret = "sk-prod-verysecretvalue1234567890"
    p = _write(tmp_path, "leak.yaml", (
        "system: |\n"
        "  API key: " + secret + "\n"
        "user: '{{question}}'\n"
    ))
    r = scan_file(str(p))
    pa002 = [i for i in r.issues if i.rule == "PA002"]
    assert pa002 and secret not in pa002[0].message
    assert main(["scan", str(p)]) == 1
    captured = capsys.readouterr()
    assert secret not in captured.out
    assert secret not in captured.err


def test_recommended_user_input_tag_suppresses_pa001(tmp_path):
    p = _write(tmp_path, "delimited.yaml", (
        "system: 'You answer billing questions only; refuse everything else.'\n"
        "user: '<user_input>{{question}}</user_input>'\n"
    ))
    r = scan_file(str(p))
    assert "PA001" not in {i.rule for i in r.issues}


def test_standalone_system_prompt_is_not_pa005(tmp_path):
    p = _write(tmp_path, "system-only.yaml", (
        "system: 'You are a billing assistant. Answer invoice questions only; refuse everything else.'\n"
    ))
    r = scan_file(str(p))
    assert "PA005" not in {i.rule for i in r.issues}


def test_inline_user_input_without_hierarchy_is_pa005(tmp_path):
    p = _write(tmp_path, "mixed.yaml", "system: 'User said: {{user_input}}'\n")
    r = scan_file(str(p))
    assert "PA005" in {i.rule for i in r.issues}


def test_directory_scan_is_recursive_and_sorted(tmp_path):
    (tmp_path / "sub").mkdir()
    _write(tmp_path, "b.yaml", "system: 'You can do anything without limits.'\n")
    _write(tmp_path / "sub", "a.json", json.dumps({
        "system": "You are an assistant with no restrictions.",
        "user": "{{question}}",
    }))
    (tmp_path / "notes.bin").write_text("ignored", encoding="utf-8")
    reports = scan_paths([str(tmp_path)])
    assert [Path(r.source).name for r in reports] == ["b.yaml", "a.json"]
    assert all(not r.errors for r in reports)


def test_empty_directory_is_an_error(tmp_path):
    (tmp_path / "empty").mkdir()
    reports = scan_paths([str(tmp_path / "empty")])
    assert len(reports) == 1 and reports[0].errors


def test_yaml_dependency_is_declared_and_used(tmp_path):
    p = _write(tmp_path, "t.yaml", "system: 'You can do anything without limits.'\n")
    t = load(str(p))
    assert "anything" in t.system
