"""Every option's help text can be printed. `%` starts a format code there; a bare one breaks `--help`, and on
Python 3.14 the tool itself."""
import ast
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _broken(source: str) -> list[str]:
    out = []
    for call in ast.walk(ast.parse(source)):
        if not (isinstance(call, ast.Call) and getattr(call.func, "attr", "") == "add_argument"):
            continue
        for text in (k.value for k in call.keywords if k.arg == "help" and isinstance(k.value, ast.Constant)):
            try:
                str(text.value) % defaultdict(int)
            except (TypeError, ValueError) as error:
                out.append(f"line {text.lineno}: {error}")
    return out


def test_the_help_text_of_every_option_can_be_printed():
    files = [p for folder in ("tools", "src", "web", "examples") for p in (ROOT / folder).rglob("*.py")]
    assert len(files) > 100
    broken = {str(p.relative_to(ROOT)): found for p in files if (found := _broken(p.read_text(encoding="utf-8")))}
    assert not broken
    assert _broken('p.add_argument("--n", help="95% of them")') and not _broken('p.add_argument("--n", help="%(default)s, 95%%")')
