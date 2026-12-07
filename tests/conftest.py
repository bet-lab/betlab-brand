import functools
import os
import shutil
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import pytest

from betlab_font import build

SITE = Path(__file__).resolve().parents[1] / "site"


@pytest.fixture(scope="session")
def built(tmp_path_factory):
    """The variable font, built once per test run: path of the WOFF2 (the TTF and the static instance sit beside it).

    BETLAB_FONT_DIR names a directory the same build already wrote (CI runs scripts/build_site.sh first and tests
    the dist/font it deploys); set it only to a build of this checkout. Without it the font is built here, and the
    pytest-xdist workers (-n) share one build under a lock instead of building it once each."""
    if os.environ.get("BETLAB_FONT_DIR"):
        out = Path(os.environ["BETLAB_FONT_DIR"]).resolve() / f"{build.FILE_STEM}.woff2"
        static = out.with_name(f"{build.STATIC_STEM}.ttf")
        missing = [p.name for p in (out, out.with_suffix(".ttf"), static, static.with_suffix(".woff2"))
                   if not p.is_file()]
        assert not missing, f"BETLAB_FONT_DIR lacks {missing}: run scripts/build_font.sh into it first"
        return out
    if not os.environ.get("PYTEST_XDIST_WORKER"):  # a plain run: no workers to share with
        return build.build_variable(tmp_path_factory.mktemp("font"))
    from filelock import FileLock
    run = tmp_path_factory.getbasetemp().parent  # the run's base temp, common to its workers
    done, failed = run / "font.built", run / "font.failed"
    with FileLock(str(run / "font.lock")):
        if failed.is_file():  # the build failed in another worker: do not run it again in each one
            pytest.fail(f"the font build failed in another worker:\n{failed.read_text()}")
        if not done.is_file():
            try:  # into this worker's own directory: a killed worker's fontmake cannot write into a later build
                path = build.build_variable(tmp_path_factory.mktemp("font"))
            except Exception as e:
                failed.write_text(f"{type(e).__name__}: {e}")
                raise
            tmp = done.with_suffix(".tmp")
            tmp.write_text(str(path))
            tmp.replace(done)  # the marker appears whole, after the files
        return Path(done.read_text())


class _Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map,
                      ".mjs": "text/javascript", ".js": "text/javascript", ".wasm": "application/wasm",
                      ".woff2": "font/woff2", ".ttf": "font/ttf"}

    def log_message(self, *args):
        pass


@pytest.fixture
def page_for(built, tmp_path):
    """page_for(engine, query, path="", ready="betlab") -> Page: a page of a copy of site/ with the session font
    (the editor, or `path` such as "type.html" whose window.<ready>.ready it waits for; ready=None returns at once,
    and `before(page)` runs before the page loads), served on 127.0.0.1, opened
    in the Playwright engine and ready. The page carries .console_errors and
    .external_requests (requests to any origin but the local server)."""
    from playwright.sync_api import sync_playwright

    root = tmp_path / "site"
    shutil.copytree(SITE, root, ignore=shutil.ignore_patterns("font", "logo"))
    (root / "font").mkdir()
    for path in (built, built.with_suffix(".ttf")):
        shutil.copy(path, root / "font" / path.name)
    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Handler, directory=str(root)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = f"http://127.0.0.1:{server.server_port}"
    pw = sync_playwright().start()
    browsers = {}

    def open_page(engine: str, query: str = "", path: str = "", ready: str | None = "betlab", drop: tuple[str, ...] = (),
                  before=None):
        if engine not in browsers:
            browsers[engine] = getattr(pw, engine).launch()
        page = browsers[engine].new_page(viewport={"width": 1280, "height": 800})
        page.console_errors, page.external_requests = [], []
        page.on("console", lambda m: m.type == "error" and page.console_errors.append(m.text))
        page.on("pageerror", lambda e: page.console_errors.append(str(e)))

        def on_request(request):
            url = urlparse(request.url)
            if url.scheme in ("http", "https", "ws", "wss") and f"{url.scheme}://{url.netloc}" != origin:
                page.external_requests.append(request.url)
        page.on("request", on_request)
        for name in drop:  # files to serve as missing (404), e.g. "font/betlabSans-VF.ttf"
            (root / name).unlink(missing_ok=True)
        if before:  # e.g. page.route(...) to hold a request
            before(page)
        page.goto(f"{origin}/{path}{query}")
        if ready is None:  # the caller waits for what it needs
            return page
        page.wait_for_function(f"window.{ready} && window.{ready}.ready", timeout=10_000)
        page.evaluate(f"{ready}.ready")
        return page

    try:
        yield open_page
    finally:
        for browser in browsers.values():
            browser.close()
        pw.stop()
        server.shutdown()
        server.server_close()
