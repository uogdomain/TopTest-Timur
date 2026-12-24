"""Запустить из корня проекта после установки Playwright и Chromium."""

import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import ProxyHandler, build_opener

from playwright.sync_api import sync_playwright

from app.localdb import database


def check_page(page, base):
    page.set_default_timeout(10000)
    page.goto(base + "/docs")
    page.locator(".opblock").first.wait_for()

    def run(method, path, status=200, post_id=None):
        endpoint = path.replace("{post_id}", str(post_id))
        op = page.locator(".opblock-" + method.lower()).filter(
            has=page.locator(".opblock-summary-path", has_text=path)
        )
        if path == "/api/posts":
            op = op.filter(
                has_not=page.locator(".opblock-summary-path", has_text="{post_id}")
            )
        op.locator(".opblock-summary").click()
        toggle = op.locator(".try-out__btn")
        if toggle.inner_text().strip() == "Try it out":
            toggle.click()
        if post_id is not None:
            op.locator("tr[data-param-name='post_id'] input").fill(str(post_id))
        with page.expect_response(
            lambda r: r.url == base + endpoint and r.request.method == method
        ) as response:
            op.locator("button.execute").click()
        result = response.value
        print(method, endpoint, result.status, flush=True)
        assert result.status == status, f"Ожидался HTTP {status}"
        data = result.json() if status != 204 else None
        op.locator(".opblock-summary").click()
        return data

    account = run("POST", "/api/registration")["item"]
    session = run("POST", "/api/login")
    assert session["id"] == account["id"]
    page.locator("button.authorize").first.click()
    page.locator(".auth-container input").fill(session["token"])
    page.locator(".auth-container button.authorize").click()
    page.locator(".dialog-ux button.btn-done").click()
    post = run("POST", "/api/createPost")["item"]
    assert run("GET", "/api/posts") == [post]
    target = "/api/posts/{post_id}"
    assert run("GET", target, post_id=post["id"]) == post
    updated = run("PUT", target, post_id=post["id"])
    assert updated["title"] != post["title"]
    assert run("GET", "/api/posts") == [updated]
    run("DELETE", target, 204, post["id"])
    assert run("GET", "/api/posts") == []
    run("GET", target, 404, post["id"])


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def main(check=check_page):
    with TemporaryDirectory() as tmp, database(Path(tmp), port=free_port()) as url:
        run_server(tmp, url, check)


def run_server(tmp, url, check=check_page):
    port = free_port()
    base = f"http://127.0.0.1:{port}"
    server = subprocess.Popen(
        [sys.executable, "main.py"],
        cwd=Path(__file__).parent,
        env={
            **os.environ,
            "TOPTEST_PORT": str(port),
            "TOPTEST_HOME": tmp,
            "DATABASE_URL": url,
        },
    )
    try:
        client = build_opener(ProxyHandler({}))
        for _ in range(120):
            if server.poll() is not None:
                raise RuntimeError("Не удалось запустить API")
            try:
                with client.open(base + "/health", timeout=1) as response:
                    if response.status == 200:
                        break
            except OSError:
                time.sleep(0.1)
        else:
            raise TimeoutError("Сервер не ответил")
        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                headless=True, executable_path=os.getenv("CHROMIUM")
            )
            try:
                check(browser.new_page(), base)
            finally:
                browser.close()
    finally:
        server.terminate()
        server.wait(timeout=15)


if __name__ == "__main__":
    main()
