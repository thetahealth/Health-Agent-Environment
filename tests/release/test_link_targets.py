"""Every link in the documentation must resolve inside the tree it ships in.

The scan is `tools/validation/doc_links.py`, which also backs the maintainers' release gate. This file
ships with the public tree, so a broken link there -- including a README link written as
an absolute GitHub URL, which no other check reads -- turns the public test run red.
"""
from _paths import ROOT as _TEST_ROOT
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import threading

import pytest

ROOT = _TEST_ROOT
SPEC = importlib.util.spec_from_file_location("doc_links", ROOT / 'tools/validation/doc_links.py')
DL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(DL)


def test_every_link_resolves():
    # Manuscript sources are not release documents; their generated supplement
    # is checked at its installed location under docs/.
    files = DL.markdown_files()
    r = DL.scan(files=files)
    assert r["total"] > 50, f"only {r['total']} links scanned: the scan has lost its surface"
    assert r["broken"] == []


def _tree(tmp_path, readme):
    (tmp_path / "docs").mkdir(exist_ok=True)
    (tmp_path / "docs" / "DATA_CARD.md").write_text("card\n", encoding="utf-8")
    (tmp_path / "README.md").write_text(readme, encoding="utf-8")
    return DL.scan(tmp_path)


def test_a_broken_local_link_is_caught(tmp_path):
    ok = _tree(tmp_path, "[card](docs/DATA_CARD.md)\n")
    bad = _tree(tmp_path, "[card](docs/DATA_CARD_GONE.md)\n")
    assert (ok["total"], ok["broken"]) == (1, [])
    assert bad["broken"] == [("README.md", "docs/DATA_CARD_GONE.md")]


def test_a_broken_repository_url_is_caught_whatever_the_ref(tmp_path):
    base = f"https://github.com/{DL.REPO}/blob"
    raw = f"https://raw.githubusercontent.com/{DL.REPO}"
    ok = _tree(tmp_path, f"[a]({base}/main/docs/DATA_CARD.md#x)\n"
                         f'<img src="{raw}/v1.1.1/docs/DATA_CARD.md">\n')
    bad = _tree(tmp_path, f"[a]({base}/v9.9.9/docs/GONE.md)\n")
    assert (ok["total"], ok["broken"]) == (2, [])
    assert bad["broken"] == [("README.md", "docs/GONE.md")]


def test_other_sites_and_code_are_not_links(tmp_path):
    r = _tree(tmp_path, "[x](https://example.org/a.md) `[y](nope.md)`\n"
                        "```\n[z](nope.md)\n```\n[w](#anchor)\n")
    assert (r["total"], r["broken"]) == (0, [])


def test_quarter_archives_do_not_hide_broken_current_links(tmp_path):
    (tmp_path / 'progress-log-archive').mkdir()
    (tmp_path / 'progress-log-archive/2026-Q4.md').write_text('[old](original.md)\n')
    (tmp_path / 'README.md').write_text('[current](missing.md)\n')
    r = DL.scan(tmp_path)
    assert r['archived'] == 1
    assert r['broken'] == [('README.md', 'missing.md')]
    assert r['total'] == 2


def test_the_documents_and_the_graph_name_the_pages_that_are_asked_for(tmp_path):
    (tmp_path / "graph").mkdir()
    (tmp_path / "graph/sources.yaml").write_text("a:\n  url: https://example.org/guideline#part\n", encoding="utf-8")
    (tmp_path / "README.md").write_text(
        f"[a](https://example.org/a.html#x) [b](docs/DATA_CARD.md) `[c](https://example.org/c)`\n"
        f"[Lancet](https://doi.org/10.1016/S0140-6736(25)01578-8), then (a remark)\n"
        f"[d](https://github.com/{DL.REPO}/blob/main/README.md) [e](https://github.com/{DL.REPO}/issues)\n", encoding="utf-8")
    assert DL.outside(tmp_path) == {
        "https://example.org/a.html": {"README.md"}, "https://example.org/guideline": {"graph/sources.yaml"},
        "https://doi.org/10.1016/S0140-6736(25)01578-8": {"README.md"},
        f"https://github.com/{DL.REPO}/issues": {"README.md"}}
    assert len(DL.outside()) > 600, "the check of cited pages has lost its surface"


def test_only_a_page_its_site_calls_gone_counts(monkeypatch):
    asked = []

    class Site(BaseHTTPRequestHandler):
        def do_GET(self):
            asked.append(self.path)
            status = 200 if asked.count("/late") > 1 and self.path == "/late" else int(self.path.split("-")[-1]) if "-" in self.path else 404
            self.send_response(status)
            self.send_header("Location", "/moved-200")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Site)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(DL, "PAUSE", 0)
    monkeypatch.setattr(DL, "AGAIN", 0)
    page = f"http://127.0.0.1:{server.server_port}".__add__
    lost, unclear = DL.gone(map(page, ["/ok-200", "/old-302", "/removed-404", "/removed-410", "/late", "/blocked-403"]))
    assert sorted(lost) == [page("/removed-404"), page("/removed-410")] and unclear == [page("/blocked-403")]
    # A site that turns the check away is left alone after three answers.
    asked.clear()
    assert DL.gone(map(page, [f"/{n}-429" for n in range(9)])) == ([], [page(f"/{n}-429") for n in range(9)]) and len(asked) == 3
    server.shutdown()
    # No such host: the site itself is gone.
    monkeypatch.setattr(DL.socket, "getaddrinfo", lambda *a, **k: (_ for _ in ()).throw(DL.socket.gaierror(DL.socket.EAI_NONAME, "unknown")))
    assert DL.ask("http://gone.invalid/") == DL.GONE


@pytest.mark.parametrize(("lost", "unclear", "code", "said"), [
    ([], ["https://a.org/2"], 0, "0 of 3 cited pages are gone; 1 could not be asked for: a.org 1"),
    (["https://a.org/1"], [], 1, "https://a.org/1 <- README.md, docs/graph.md"),
    ([], ["https://a.org/1", "https://a.org/2"], 1, "most sites gave no answer"),
])
def test_the_check_of_cited_pages_says_what_it_found(monkeypatch, capsys, lost, unclear, code, said):
    cited = {f"https://a.org/{n}": {"docs/graph.md", "README.md"} for n in (1, 2, 3)}
    monkeypatch.setattr(DL, "outside", lambda: cited)
    monkeypatch.setattr(DL, "gone", lambda urls: (lost, unclear))
    monkeypatch.setattr(DL.sys, "argv", ["doc_links.py", "--outside"])
    assert DL.main() == code and said in capsys.readouterr().out
