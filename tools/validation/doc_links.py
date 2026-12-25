"""Which links in the Markdown documents do not resolve inside this tree, and which cited pages are gone.

    python tools/validation/doc_links.py             # print broken links, exit 1 if any
    python tools/validation/doc_links.py --outside   # ask other sites for the pages we cite, exit 1 if any is gone

Without an option two kinds of link are checked:

* **local links** -- `[text](path)` relative to the document, in every Markdown
  file of the tree;
* **links to this repository on GitHub** -- `github.com/<repo>/blob|tree/<ref>/<path>`
  and `raw.githubusercontent.com/<repo>/<ref>/<path>`. The READMEs use these so the
  links also work on the PyPI page, and a scanner that skips every `http` link never
  looks at them. The ref is ignored: the README writes `main`, a release pins a tag,
  and either way the path has to exist in the tree being released.

The same scan serves `tests/release/test_link_targets.py` (which ships, so the public tree checks
itself) and the maintainers' release gate; there is one way to read a link here.

`--outside` needs the network, so no test runs it: `weekly.yml` does. It asks for every page on another site
that the current documents and the sources of the clinical graph name. Only a page that its site calls gone, or
whose site no longer exists, counts: many publishers turn programs away, which says nothing about the page. When
most sites give no answer the check fails as well, because it has checked nothing.

SYNTHETIC, evaluation use only, not medical advice.
"""
from __future__ import annotations

# Direct file execution and imports select the same marked checkout.
import sys as _tool_sys
from pathlib import Path as _ToolPath
for _tool_root in _ToolPath(__file__).resolve().parents:
    if (_tool_root / "pyproject.toml").is_file() and (_tool_root / "tools").is_dir():
        _tool_sys.path.insert(0, str(_tool_root))
        break
else:
    raise FileNotFoundError(f"Cannot locate repository root from {__file__}")
from tools._bootstrap import bootstrap as _tool_bootstrap, repository_root as _repository_root
_tool_bootstrap(__file__)

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import pathlib
import re
import socket
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = _repository_root(__file__)
REPO = "thetahealth/Health-Agent-Environment"

#: Superseded records keep the links of the layout they were written in, on purpose:
#: repointing them would rewrite history. Counted and reported, never read as clean.
ARCHIVE = ("docs/archive/", "progress-log-archive/")

#: Directories that are never part of the documentation, when the tree is not a git
#: checkout and the file list comes from the filesystem.
_SKIP_DIRS = {".git", ".venv", "node_modules", "results", "reports", "_scratch",
              "_llm_cache", "dist", "build", "__pycache__"}

# Strip fenced blocks *before* inline spans: a ``` fence is three backticks, and an
# inline-span pattern run first pairs two of them and shifts every pairing after it.
_FENCE = re.compile(r"^```.*?^```", re.M | re.S)
_CODE_SPAN = re.compile(r"`[^`\n]*`")
_LINK = re.compile(r"\[[^\]]*\]\(((?:[^()\s]|\([^()\s]*\))+)[^)]*\)")   # a DOI may hold a pair of parentheses
_IMG = re.compile(r'<img src="([^"]+)"')
_HREF = re.compile(r'<a href="([^"]+)"')


#: Where the clinical graph names its sources.
_SOURCE = re.compile(r"^\s*(?:- )?url: ['\"]?(\S+?)['\"]?$", re.M)
PAUSE = 0.3                     # seconds between two requests to one site
AGAIN = 20                      # seconds before a page that seemed gone is asked for once more
GONE, THERE, UNCLEAR = "gone", "there", "unclear"


def _links(text: str) -> list[str]:
    """Every link target of a Markdown text, without its code."""
    text = _CODE_SPAN.sub(" ", _FENCE.sub(" ", text))
    return [raw.strip() for raw in _LINK.findall(text) + _IMG.findall(text) + _HREF.findall(text)]


def _repo_url(repo: str) -> re.Pattern:
    r = re.escape(repo)
    return re.compile(rf"^https://(?:github\.com/{r}/(?:blob|tree)/[^/]+|"
                      rf"raw\.githubusercontent\.com/{r}/[^/]+)/([^?#]*)")


def markdown_files(root: pathlib.Path = ROOT) -> list[str]:
    """Tracked Markdown files in a git checkout; every Markdown file otherwise."""
    if (root / ".git").exists():
        p = subprocess.run(["git", "-c", "core.quotePath=false", "ls-files", "*.md"],
                           cwd=root, capture_output=True, text=True)
        if p.returncode == 0:
            return sorted(x for x in p.stdout.splitlines() if x)
    return sorted(f.relative_to(root).as_posix() for f in root.rglob("*.md")
                  if not _SKIP_DIRS & set(f.relative_to(root).parts[:-1]))


def scan(root: pathlib.Path = ROOT, files: list[str] | None = None,
         repo: str = REPO) -> dict:
    """`{"broken": [(doc, target)], "archived": n, "total": n}` over `files` (default: all)."""
    url = _repo_url(repo)
    broken, archived, total = [], 0, 0
    for rel in (markdown_files(root) if files is None else files):
        md = root / rel
        for raw in _links(md.read_text(encoding="utf-8", errors="ignore")):
            m = url.match(raw)
            if m:
                target, resolved = m.group(1).rstrip("/"), root / m.group(1)
            elif raw.startswith(("http:", "https:", "mailto:", "#")):
                continue
            else:
                target = raw.split("#")[0].split("?")[0]
                if not target:
                    continue
                resolved = md.parent / target
            total += 1
            if resolved.exists():
                continue
            if rel.startswith(ARCHIVE):
                archived += 1
            else:
                broken.append((rel, target))
    return {"broken": broken, "archived": archived, "total": total}


def outside(root: pathlib.Path = ROOT, repo: str = REPO) -> dict[str, set[str]]:
    """Every page on another site that the current documents and the clinical graph name, with the files that name it."""
    ours, found = _repo_url(repo), defaultdict(set)
    for rel in markdown_files(root):
        if not rel.startswith(ARCHIVE):
            for raw in _links((root / rel).read_text(encoding="utf-8", errors="ignore")):
                if raw.startswith(("http:", "https:")) and not ours.match(raw):
                    found[raw.split("#")[0]].add(rel)
    for path in sorted((root / "graph").glob("*.yaml")):
        for url in _SOURCE.findall(path.read_text(encoding="utf-8")):
            found[url.split("#")[0]].add(path.relative_to(root).as_posix())
    return dict(found)


class _First(HTTPRedirectHandler):
    """Keep the first answer: doi.org forwards to the publisher only when the DOI exists."""

    def redirect_request(self, *args, **kwargs):
        return None


def ask(url: str) -> str:
    """What its site says about a page."""
    first = urlsplit(url).hostname == "doi.org"
    request = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; link-check/1.0)", "Accept": "*/*"})
    try:
        with (build_opener(_First) if first else build_opener()).open(request, timeout=20):
            return THERE
    except HTTPError as error:
        return GONE if error.code in (404, 410) else THERE if first and error.code < 400 else UNCLEAR
    except URLError as error:
        return GONE if isinstance(error.reason, socket.gaierror) and error.reason.errno == socket.EAI_NONAME else UNCLEAR
    except (OSError, ValueError):
        return UNCLEAR


def _site(urls: list[str]) -> dict[str, str]:
    """Ask one site for its pages, one after the other; three unclear answers in a row, and the rest are not asked."""
    said: dict[str, str] = {}
    for url in urls:
        if list(said.values())[-3:] == [UNCLEAR] * 3:
            said[url] = UNCLEAR
            continue
        said[url] = ask(url)
        time.sleep(PAUSE)
    return said


def gone(urls) -> tuple[list[str], list[str]]:
    """The pages that are gone, and those whose site did not say."""
    sites = defaultdict(list)
    for url in sorted(urls):
        sites[urlsplit(url).hostname].append(url)
    with ThreadPoolExecutor(32) as pool:
        said = {url: answer for site in pool.map(_site, sites.values()) for url, answer in site.items()}
    if lost := [url for url, answer in said.items() if answer == GONE]:
        time.sleep(AGAIN)
        said.update({url: ask(url) for url in lost})
    return [url for url, answer in said.items() if answer == GONE], [url for url, answer in said.items() if answer == UNCLEAR]


def main() -> int:
    if sys.argv[1:] == ["--outside"]:
        cited = outside()
        lost, unclear = gone(cited)
        for url in lost:
            print(f"{url} <- {', '.join(sorted(cited[url]))}")
        sites = Counter(urlsplit(url).hostname for url in unclear)
        print(f"{len(lost)} of {len(cited)} cited pages are gone; {len(unclear)} could not be asked for"
              + (": " + ", ".join(f"{site} {n}" for site, n in sites.most_common()) if sites else ""))
        if unheard := len(unclear) > len(cited) / 2:
            print("most sites gave no answer: the network of this machine, not the pages")
        return 1 if lost or unheard else 0
    r = scan()
    for doc, target in r["broken"]:
        print(f"{doc} -> {target}")
    tail = f" ({r['archived']} more in {ARCHIVE}, excluded by design)" if r["archived"] else ""
    print(f"{len(r['broken'])} broken of {r['total']} links{tail}")
    return 1 if r["broken"] else 0


if __name__ == "__main__":
    sys.exit(main())
