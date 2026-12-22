"""The tracer lives with the CLI so `agentic reflect` and the trials read transcripts the same way."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'scripts'))
from agentic_dev.transcript import PARSERS, SKILLS, claude_events, codex_events, detect, json_lines, judge, measure  # noqa: E402,F401
