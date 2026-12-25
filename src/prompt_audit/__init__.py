"""prompt-audit — LLM system prompt template auditor."""
__version__ = "0.2.0"

from prompt_audit.model import Template, TemplateError, load
from prompt_audit.rules import RULES, check_template
from prompt_audit.engine import Report, exit_code, scan_file, scan_paths, summary_line

__all__ = [
    "Template", "TemplateError", "load", "RULES", "check_template",
    "Report", "exit_code", "scan_file", "scan_paths", "summary_line",
]
