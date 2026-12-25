"""What the pages of the demo share - colours, header, switches, footer - put into a page's template.

SYNTHETIC data, evaluation only, not medical advice.
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARTS = {"/*__SITE_CSS__*/": "_site.css", "<!--__SITE_HEADER__-->": "_site_header.html", "/*__SITE_JS__*/": "_site.js"}
FOOTER = "<!--__SITE_FOOTER__-->"                           # of the pages that scroll


def page(template: Path, data: dict, *, name: str, built_with: str, more: dict[str, str] | None = None) -> str:
    """The template with the shared parts and the data in it; `name` is the file it becomes, `built_with` the command.

    `more` holds further places of the template and what goes there.
    """
    text = template.read_text(encoding="utf-8")
    parts = PARTS | ({FOOTER: "_site_footer.html"} if FOOTER in text else {})
    fills = {mark: (HERE / part).read_text(encoding="utf-8").rstrip("\n") for mark, part in parts.items()}
    header = "<!--__SITE_HEADER__-->"
    fills[header] = fills[header].replace(f'href="{name}" data-t', f'href="{name}" aria-current="page" data-t')
    fills |= more or {}
    fills["__DATA__"] = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    if wrong := [mark for mark in fills if text.count(mark) != 1]:
        raise SystemExit(f"{template.name} needs exactly one {' and one '.join(wrong)}")
    for mark, fill in fills.items():
        text = text.replace(mark, fill)
    return (f"<!-- Generated file, do not hand-edit (生成物，勿手改). Edit `{template.name}`, `_site*` or the data, then run "
            f"`{built_with}`. -->\n{text}")


def write_or_check(built: str, out: Path, check: bool, command: str) -> int:
    """Write the page, or say whether the one on disk is the build of its sources."""
    if check:
        same = out.is_file() and out.read_text(encoding="utf-8") == built
        print(f"{out.name} is the build of its sources" if same else f"{out.name} is out of date; run {command}")
        return int(not same)
    out.write_text(built, encoding="utf-8")
    print(f"{out}: {len(built.encode()) / 1024:.0f} KB")
    return 0
