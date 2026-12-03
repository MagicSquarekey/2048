# -*- coding: utf-8 -*-
# @Function: 网页版 Playwright 测试夹具 / Web build Playwright fixtures

import functools
import http.server
import socketserver
import threading
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api", reason="Playwright is required for web tests")
from playwright.sync_api import sync_playwright  # noqa: E402

WEB_DIR = Path(__file__).resolve().parents[2] / "web"


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):  # noqa: D401
        pass


@pytest.fixture(scope="session")
def server_url():
    handler = functools.partial(_QuietHandler, directory=str(WEB_DIR))
    with socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_address[1]}/"
        finally:
            server.shutdown()
            thread.join(timeout=5)


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        instance = p.chromium.launch(headless=True)
        try:
            yield instance
        finally:
            instance.close()


def _attach_error_collection(page, errors):
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.on("pageerror", lambda exc: errors.append(str(exc)))


@pytest.fixture
def page(browser, server_url):
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    errors = []
    page = context.new_page()
    _attach_error_collection(page, errors)
    page.goto(server_url, wait_until="load")
    page.evaluate("try { localStorage.clear(); } catch (e) {}")
    page.reload(wait_until="load")
    page.wait_for_function("window.__2048 !== undefined")
    page.evaluate("window.__2048.setInstant(true)")
    yield page
    assert not errors, f"console/page errors: {errors}"
    context.close()


@pytest.fixture
def mobile_page(browser, server_url):
    context = browser.new_context(
        viewport={"width": 390, "height": 844},
        is_mobile=True,
        has_touch=True,
        device_scale_factor=2,
    )
    errors = []
    page = context.new_page()
    _attach_error_collection(page, errors)
    page.goto(server_url, wait_until="load")
    page.evaluate("try { localStorage.clear(); } catch (e) {}")
    page.reload(wait_until="load")
    page.wait_for_function("window.__2048 !== undefined")
    page.evaluate("window.__2048.setInstant(true)")
    yield page
    assert not errors, f"console/page errors: {errors}"
    context.close()
