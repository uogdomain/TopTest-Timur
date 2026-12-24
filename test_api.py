"""HTTP и PostgreSQL. Временный кластер не использует БД приложения или .env."""

import os
import socket
import unittest
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import jwt
import psycopg
import yaml
from argon2 import PasswordHasher
from fastapi.openapi.utils import get_openapi
from fastapi.testclient import TestClient
from openapi_spec_validator import validate
from PIL import Image

from app.db import connect
from app.localdb import database
from main import create_app
from show_posts import select_posts
from test_validation import VALID


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


POST = {"title": "Мой пост", "description": "Коротко", "content": "Полный текст"}


def photo(fmt="PNG"):
    buf = BytesIO()
    Image.new("RGB", (4, 4), "green").save(buf, fmt)
    return buf.getvalue()


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = Path(cls.enterClassContext(TemporaryDirectory()))
        cls.url = cls.enterClassContext(database(cls.home, port=free_port()))
        cls.app = create_app(cls.url, cls.home)
        cls.client = cls.enterClassContext(TestClient(cls.app))

    def setUp(self):
        self.store = self.app.state.store
        with connect(self.url) as conn:
            conn.execute("TRUNCATE posts, users, images RESTART IDENTITY")
        for f in self.store.directory.iterdir():
            f.unlink()

    def register(self, data=None, image=None):
        data = VALID if data is None else data
        parts = {k: (None, v) for k, v in data.items()}
        if image:
            parts["image"] = image
        return self.client.post("/api/registration", files=parts)

    def login(self, **changes):
        body = {"username": VALID["username"], "password": VALID["password"], **changes}
        return self.client.post("/api/login", json=body)

    def token(self):
        self.assertEqual(self.register().status_code, 200)
        return {"X-Auth-Token": self.login().json()["token"]}

    def test_contract(self):
        schema = self.client.get("/openapi.json").json()
        validate(schema)
        self.assertEqual(yaml.safe_load(self.client.get("/openapi.yaml").text), schema)
        published = {
            (path, method.upper())
            for path, defs in schema["paths"].items()
            for method in defs
        }
        generated = get_openapi(
            title="TopTest", version=schema["info"]["version"], routes=self.app.routes
        )
        implemented = {
            (path, method.upper())
            for path, defs in generated["paths"].items()
            if path.startswith("/api/") or path == "/health"
            for method in defs
        }
        for path, method in published:
            self.assertNotIn(self.client.request(method, path).status_code, (404, 405))
        self.assertEqual(implemented, published)
        self.assertIn(
            "/swagger-assets/swagger-ui-bundle.js", self.client.get("/docs").text
        )
        self.assertEqual(
            self.client.get("/health").json(),
            {"status": "ok", "database": "PostgreSQL"},
        )

    def test_browser_pages(self):
        for path in (
            "/",
            "/login",
            "/registration",
            "/blog",
            "/posts/new",
            "/posts/1",
            "/posts/1/edit",
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertIn("/assets/app.js", response.text)
        self.assertIn(
            "javascript", self.client.get("/assets/app.js").headers["content-type"]
        )
        self.assertEqual(self.client.get("/api/missing").status_code, 404)
        self.assertEqual(self.client.get("/assets/.env").status_code, 404)

    def test_codespace_host(self):
        settings = {
            "CODESPACE_NAME": "test-space",
            "GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN": "app.github.dev",
            "TOPTEST_PORT": "8000",
        }
        with patch.dict(os.environ, settings):
            app = create_app(self.url, self.home)
        with TestClient(app) as client:
            for name, status in (("test-space", 200), ("another", 400)):
                response = client.get(
                    "/", headers={"host": f"{name}-8000.app.github.dev"}
                )
                self.assertEqual(response.status_code, status)

    def test_account_and_login(self):
        registered = self.register()
        self.assertEqual(registered.status_code, 200)
        self.assertEqual(
            registered.json(),
            {"item": {"id": 1, "username": "demo128", "status": "active"}},
        )

        row = self.store.account(VALID["username"])
        self.assertNotIn("password", row)
        self.assertTrue(
            PasswordHasher().verify(row["password_hash"], VALID["password"])
        )
        self.assertIsNone(row["avatar_id"])
        result = self.login()
        self.assertEqual(result.status_code, 200)
        account = result.json()
        self.assertTrue(account.pop("token"))
        self.assertEqual(account, {"id": 1, "username": "demo128", "roles": ["R_USER"]})

    def test_invalid_registration(self):
        response = self.register({})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["message"][0]["code"], "3")
        response = self.register({"firstName": "Анна"})
        self.assertEqual(response.status_code, 400)
        errors = response.json()
        self.assertEqual(errors["error"], "validation unsuccessful")
        self.assertEqual(len(errors["message"]), 5)
        for err in errors["message"]:
            self.assertEqual(set(err), {"code", "path", "message"})
            self.assertEqual(err["code"], "1")

    def test_duplicate_fields_and_rollback(self):
        self.register()
        for change, paths in (
            ({"phone": "+79000000001"}, ["username"]),
            ({"username": "other"}, ["phone"]),
            ({}, ["username", "phone"]),
        ):
            result = self.register(
                {**VALID, **change}, ("face.png", photo(), "image/png")
            )
            self.assertEqual(result.status_code, 400)
            errors = result.json()["message"]
            self.assertEqual([e["path"] for e in errors], paths)
            self.assertTrue(all(e["code"] == "2" for e in errors))

        with connect(self.url) as conn:
            self.assertEqual(
                conn.execute("SELECT COUNT(*) AS n FROM users").fetchone()["n"], 1
            )
            self.assertEqual(
                conn.execute("SELECT COUNT(*) AS n FROM images").fetchone()["n"], 0
            )
        self.assertEqual(list(self.store.directory.iterdir()), [])

    def test_simultaneous_registration(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            calls = [pool.submit(self.register) for _ in range(2)]
            self.assertEqual(
                sorted(job.result().status_code for job in calls), [200, 400]
            )

    def test_avatar(self):
        for index, (suffix, fmt) in enumerate(
            (("png", "PNG"), ("jpg", "JPEG"), ("jpeg", "JPEG"))
        ):
            data = {**VALID, "username": f"user{index}", "phone": f"+7900000000{index}"}
            body = photo(fmt)
            result = self.register(
                data, (f"face.{suffix}", body, "image/" + fmt.lower())
            )
            self.assertEqual(result.status_code, 200)

            with connect(self.url) as conn:
                name = conn.execute(
                    "SELECT local_path FROM images JOIN users ON images.id=users.avatar_id WHERE username=%s",
                    (data["username"],),
                ).fetchone()["local_path"]
            self.assertEqual((self.store.directory / name).read_bytes(), body)

    def test_bad_image(self):
        for name, body in (
            ("face.png", b"invalid"),
            ("a.txt", photo()),
            ("f.jpg", photo()),
            ("f.png", b"0" * (2097152 + 1)),
        ):
            response = self.register(image=(name, body, "image/png"))
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.json()["message"][0]["path"], "image")

    def test_login_errors(self):
        self.register()
        for field in ("username", "password"):
            response = self.client.post("/api/login", json={field: VALID[field]})
            missing = "username" if field == "password" else "password"
            self.assertEqual(response.status_code, 400)
            self.assertEqual(
                response.json()["message"], f'The key "{missing}" must be provided.'
            )
        for body in (b"[]", b"{", b"{}"):
            r = self.client.post(
                "/api/login", content=body, headers={"Content-Type": "application/json"}
            )
            self.assertEqual(
                r.json(),
                {
                    "error": "critical",
                    "code": 400,
                    "message": 'The key "password" | "username" must be provided.',
                },
            )
        for change in ({"username": "unknown"}, {"password": "nope"}):
            response = self.login(**change)
            self.assertEqual(response.status_code, 401)
            self.assertEqual(
                response.json(),
                {"error": "Invalid credentials.", "code": 401, "message": ""},
            )

    def test_token(self):
        self.token()
        expired = jwt.encode(
            {"sub": "1", "username": "demo128", "exp": 1},
            self.app.state.key,
            algorithm="HS256",
        )
        for h in ({}, {"X-Auth-Token": "incorrect"}, {"X-Auth-Token": expired}):
            response = self.client.get("/api/posts", headers=h)
            self.assertEqual(response.status_code, 403)
            self.assertEqual(
                response.json(),
                {
                    "code": 403,
                    "error": "Необходимо авторизоваться",
                    "message": "No API token provided or is not valid",
                },
            )

    def send(
        self, headers, fields=None, image=None, path="/api/createPost", method="POST"
    ):
        parts = {k: (None, v) for k, v in (POST if fields is None else fields).items()}
        if image is not None:
            parts["image"] = image
        return self.client.request(method, path, headers=headers, files=parts)

    def test_protected_operations(self):
        for method, path in (
            ("GET", "/api/posts"),
            ("POST", "/api/createPost"),
            ("GET", "/api/posts/1"),
            ("PUT", "/api/posts/1"),
            ("DELETE", "/api/posts/1"),
        ):
            for headers in ({}, {"X-Auth-Token": "wrong"}):
                result = self.client.request(method, path, headers=headers)
                self.assertEqual(result.status_code, 403)
                self.assertEqual(result.json()["error"], "Необходимо авторизоваться")

    def test_post_limits(self):
        h = self.token()
        for field, n in (("title", 40), ("description", 100), ("content", 1000)):
            self.assertEqual(self.send(h, {**POST, field: "А" * n}).status_code, 200)
            result = self.send(h, {**POST, field: "Б" * (n + 1)})
            self.assertEqual(result.status_code, 400)
            self.assertEqual(result.json()["message"], f"{n} символов максимум")
            self.assertEqual(self.send(h, {**POST, field: "   "}).status_code, 400)
        self.assertEqual(len(self.store.feed()), 3)

    def test_post_photos(self):
        h = self.token()
        body = photo().ljust(2097152, b"\x00")
        self.assertEqual(
            self.send(h, image=("bad.png", body + b"A", "image/png")).status_code, 400
        )
        self.assertEqual(
            self.send(h, image=("bad.jpg", photo(), "image/jpeg")).status_code, 400
        )
        self.assertEqual(
            self.send(h, image=("bad.png", b"123", "image/png")).status_code, 400
        )
        response = self.send(h, image=("post.png", body, "image/png"))
        self.assertEqual(response.status_code, 200)
        href = response.json()["item"]["mainImage"]["cdnUrl"]
        self.assertEqual(self.client.get(href).content, body)
        self.assertEqual(len(self.store.feed()), 1)

    def test_feed_and_detail(self):
        h = self.token()
        self.assertEqual(self.client.get("/api/posts", headers=h).json(), [])
        first = self.send(h).json()["item"]
        second = self.send(
            h, {**POST, "title": "Новое"}, ("пример.jpg", photo("JPEG"), "image/jpeg")
        ).json()["item"]
        self.assertEqual(
            set(first),
            {
                "title",
                "id",
                "description",
                "content",
                "authorId",
                "mainImage",
                "createdAt",
            },
        )
        self.assertIsNone(first["mainImage"])
        self.assertEqual(first["authorId"], 1)
        self.assertEqual(
            self.client.get("/api/posts", headers=h).json(), [second, first]
        )
        self.assertEqual(self.client.get("/api/posts/2", headers=h).json(), second)
        self.assertEqual(
            self.client.get(second["mainImage"]["cdnUrl"]).status_code, 200
        )

    def test_shared_feed_and_post_selection(self):
        owner = self.token()
        self.register({**VALID, "username": "second", "phone": "+79000000042"})
        other = {"X-Auth-Token": self.login(username="second").json()["token"]}
        first = self.send(owner).json()["item"]
        second = self.send(
            other,
            {**POST, "title": "Вторая запись"},
            ("image.jpeg", photo("JPEG"), "image/jpeg"),
        ).json()["item"]
        self.assertNotEqual(first["authorId"], second["authorId"])
        for headers in (owner, other):
            self.assertEqual(
                self.client.get("/api/posts", headers=headers).json(), [second, first]
            )
        with psycopg.connect(self.url) as conn:
            rows = select_posts(conn)
        self.assertEqual(
            rows[0][:4],
            (
                second["id"],
                second["title"],
                second["authorId"],
                second["mainImage"]["id"],
            ),
        )
        self.assertEqual(
            rows[1][:4], (first["id"], first["title"], first["authorId"], None)
        )

    def test_post_sort_by_date_then_id(self):
        h = self.token()
        for title in ("Первый", "Второй", "Третий"):
            self.send(h, {**POST, "title": title})
        with connect(self.url) as conn:
            conn.execute(
                "UPDATE posts SET created_at = CASE WHEN id = 1 THEN DATE '2026-12-20' ELSE DATE '2026-12-19' END"
            )
        self.assertEqual(
            [p["id"] for p in self.client.get("/api/posts", headers=h).json()],
            [1, 3, 2],
        )

    def test_edit_limits_preserve_image(self):
        h = self.token()
        original = self.send(h, POST, ("photo.png", photo(), "image/png")).json()[
            "item"
        ]
        for key, limit in (("title", 40), ("description", 100), ("content", 1000)):
            bad = self.send(
                h, {**POST, key: "Я" * (limit + 1)}, path="/api/posts/1", method="PUT"
            )
            self.assertEqual(bad.status_code, 400)
            self.assertEqual(
                self.client.get("/api/posts/1", headers=h).json(), original
            )
        valid = self.send(
            h,
            {"title": "Я" * 40, "description": "Я" * 100, "content": "Я" * 1000},
            path="/api/posts/1",
            method="PUT",
        )
        self.assertEqual(valid.status_code, 200)
        self.assertEqual(valid.json()["mainImage"], original["mainImage"])

    def test_update_and_delete(self):
        h = self.token()
        original = self.send(h, image=("one.png", photo(), "image/png")).json()["item"]
        path = "/api/posts/1"
        url = original["mainImage"]["cdnUrl"]
        new = {**POST, "title": "Заменённый заголовок"}
        updated = self.send(h, new, path=path, method="PUT").json()
        self.assertEqual(updated, {**original, "title": new["title"]})
        changed = self.send(
            h, POST, ("new.jpg", photo("JPEG"), "image/jpeg"), path, "PUT"
        ).json()
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertNotEqual(original["mainImage"], changed["mainImage"])
        self.assertEqual(self.client.get("/api/posts", headers=h).json(), [changed])
        r = self.send(h, {**POST, "removeImage": "true"}, path=path, method="PUT")
        self.assertIsNone(r.json()["mainImage"])
        self.assertEqual(
            self.client.get(changed["mainImage"]["cdnUrl"]).status_code, 404
        )
        deleted = self.client.delete(path, headers=h)
        self.assertEqual((deleted.status_code, deleted.content), (204, b""))
        self.assertEqual(self.client.get("/api/posts", headers=h).json(), [])
        self.assertEqual(self.client.get(path, headers=h).status_code, 404)
        self.assertEqual(self.client.delete(path, headers=h).status_code, 404)

    def test_delete_image_with_post(self):
        h = self.token()
        post = self.send(h, image=("cover.png", photo(), "image/png")).json()["item"]
        url = post["mainImage"]["cdnUrl"]
        self.assertEqual(self.client.get(url).content, photo())
        deleted = self.client.delete(f"/api/posts/{post['id']}", headers=h)
        self.assertEqual(deleted.status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)
        with connect(self.url) as conn:
            self.assertIsNone(conn.execute("SELECT id FROM images").fetchone())

    def test_health_unavailable(self):
        with patch(
            "app.store.connect", side_effect=psycopg.OperationalError("offline")
        ):
            result = self.client.get("/health")
        self.assertEqual(result.status_code, 503)
        self.assertEqual(result.json(), {"message": "База данных недоступна"})

    def test_invalid_update_keeps_original(self):
        h = self.token()
        post = self.send(h).json()["item"]
        url = "/api/posts/1"
        r = self.send(
            h,
            {**POST, "removeImage": "true"},
            ("x.png", photo(), "image/png"),
            url,
            "PUT",
        )
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.send(h, {}, path=url, method="PUT").status_code, 400)
        self.assertEqual(self.client.get(url, headers=h).json(), post)

    def test_only_owner_can_modify(self):
        owner = self.token()
        post = self.send(owner).json()["item"]
        self.register({**VALID, "username": "other", "phone": "+79000000042"})
        other = {"X-Auth-Token": self.login(username="other").json()["token"]}
        path = "/api/posts/1"
        self.assertEqual(
            self.send(
                other, {**POST, "title": "Чужие изменения"}, path=path, method="PUT"
            ).status_code,
            403,
        )
        self.assertEqual(self.client.delete(path, headers=other).status_code, 403)
        self.assertEqual(self.client.get(path, headers=owner).json(), post)

    def test_missing_post(self):
        h = self.token()
        for key in ("1", "0", "abc", "-4", "9" * 20):
            r = self.client.get("/api/posts/" + key, headers=h)
            self.assertEqual(r.status_code, 404)
            self.assertEqual(
                r.json(),
                {
                    "error": "critical",
                    "code": 404,
                    "message": "Такого поста не существует",
                },
            )


class RestartTests(unittest.TestCase):
    def test_restart_database_and_server(self):
        home = Path(self.enterContext(TemporaryDirectory(prefix="TopTest DB ")))
        port = free_port()

        def start():
            return TestClient(create_app(url="", home=home, db_port=port))

        credentials = {k: VALID[k] for k in ("username", "password")}
        with start() as client:
            response = client.post("/api/registration", data=VALID)
            self.assertEqual(response.status_code, 200)
            token = client.post("/api/login", json=credentials).json()["token"]
            h = {"X-Auth-Token": token}
            first = client.post(
                "/api/createPost",
                headers=h,
                data=POST,
                files={"image": ("photo.png", photo())},
            ).json()["item"]
            second = client.post("/api/createPost", headers=h, data=POST).json()["item"]
            updated = client.put(
                f"/api/posts/{first['id']}",
                headers=h,
                data={**POST, "title": "После правки"},
            ).json()
            deleted = f"/api/posts/{second['id']}"
            self.assertEqual(client.delete(deleted, headers=h).status_code, 204)
        self.assertFalse((home / "pgdata" / "postmaster.pid").exists())
        with start() as client:
            self.assertEqual(
                client.post("/api/login", json=credentials).status_code, 200
            )
            self.assertEqual(client.get("/api/posts", headers=h).json(), [updated])
            self.assertEqual(updated["title"], "После правки")
            self.assertEqual(client.get(first["mainImage"]["cdnUrl"]).content, photo())
            self.assertEqual(client.get(deleted, headers=h).status_code, 404)
