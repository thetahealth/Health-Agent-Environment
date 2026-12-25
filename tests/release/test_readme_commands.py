"""`tools/validation/readme_commands.py` finds the README's commands and notices one that does not work."""
from _paths import ROOT
import importlib.util

import pytest

SPEC = importlib.util.spec_from_file_location("readme_commands", ROOT / "tools/validation/readme_commands.py")
RC = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RC)

#: Stands in for the installed command: no package, no network.
HAENV = """#!/usr/bin/env bash
case "$1 $2" in
  "graph show") echo "$3: one entry" ;;
  "bench run") exit 6 ;;
  "bench board") exit 6 ;;
esac
[[ $1 != gone ]] || exit 2
"""


@pytest.fixture
def visit(tmp_path, monkeypatch):
    programs, home = tmp_path / "bin", tmp_path / "home"
    for name, text in (("haenv", HAENV), ("pip", "#!/usr/bin/env bash\n")):
        programs.mkdir(exist_ok=True)
        (programs / name).write_text(text, encoding="utf-8")
        (programs / name).chmod(0o755)
    home.mkdir()
    monkeypatch.setenv("PATH", f"{programs}:/usr/bin:/bin")
    return lambda text: RC.check("README.md", text, home)


def test_commands_that_work_pass(visit):
    assert visit('```bash\npip install haenv\nexport DEEPSEEK_API_KEY=...\nhaenv graph show "a b"\nhaenv bench run --limit 2\n```\n'
                 "```text\n$ haenv graph show gout\ngout: one entry\n```\n") == []


@pytest.mark.parametrize(("text", "said"), [
    ("```bash\npip install haenv\nhaenv gone\nhaenv graph show a\n```\n", "exit 2: haenv gone"),
    ("```bash\npip install haenv\nhaenv bench board\n```\n", "exit 6: haenv bench board"),          # only a run may
    ("```bash\npip install haenv\nX=$(false)\n```\n", "failed: X=$(false)"),
    ("```bash\npip install haenv\n```\n```text\n$ haenv graph show gout\ngout: two entries\n```\n", "gout: one entry\nand not\ngout: two entries"),
    ("```bash\nuv run haenv gone\n```\n", "no commands found"),
])
def test_what_a_visitor_runs_into_is_reported(visit, text, said):
    fault, = visit(text)
    assert said in fault


@pytest.mark.parametrize("name", ["README.md", "README.zh-CN.md"])
def test_the_readmes_have_commands_for_a_visitor(name):
    text = (ROOT / name).read_text(encoding="utf-8")
    first, *others = RC.blocks(text)
    assert "haenv graph show" in first and "haenv bench run" in first and len(others) == 2
    assert [command.split()[1] for command, _ in RC.shown(text)] == ["graph"]
    # The stand-in for the reader's model listens at the address the README uses.
    assert set(RC.re.findall(r"--base-url (\S+)", "".join([first, *others]))) == {"http://localhost:8000/v1"}
