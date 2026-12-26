import json

from prompt_audit.cli import main


def _write(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


def test_scan_reports_and_exit_code(tmp_path, capsys):
    p = _write(tmp_path, "a.yaml", (
        "system: |\n"
        "  You have access to all tools. API key: sk-prod-abc123\n"
        "  User said: {{user_input}}\n"
    ))
    assert main(["scan", str(p)]) == 1
    out = capsys.readouterr().out
    assert "PA002" in out and "PA003" in out


def test_scan_clean_exit_zero(tmp_path, capsys):
    p = _write(tmp_path, "a.yaml", (
        "system: 'Answer invoice questions only.'\n"
        "user: '<doc>{{question}}</doc>'\n"
    ))
    assert main(["scan", str(p)]) == 0
    assert "no findings" in capsys.readouterr().out


def test_missing_path_exit_two(tmp_path, capsys):
    assert main(["scan", str(tmp_path / "gone.yaml")]) == 2
    assert "no such file" in capsys.readouterr().err


def test_non_utf8_file_exit_two(tmp_path, capsys):
    p = tmp_path / "bin.yaml"
    p.write_bytes(b"\xff\xfe")
    assert main(["scan", str(p)]) == 2
    assert "not valid UTF-8" in capsys.readouterr().err


def test_rules_subcommand(tmp_path, capsys):
    assert main(["rules"]) == 0
    out = capsys.readouterr().out
    assert "PA001" in out and "PA005" in out


def test_no_command_is_usage_error(capsys):
    import pytest

    with pytest.raises(SystemExit):
        main([])


def test_output_file(tmp_path):
    p = _write(tmp_path, "a.yaml", "system: 'You can do anything.'\n")
    out = tmp_path / "report.txt"
    assert main(["scan", str(p), "-o", str(out)]) == 1
    assert "PA003" in out.read_text(encoding="utf-8")
