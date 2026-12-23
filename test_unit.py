"""Проверки бизнес-правил без HTTP-сервера и подключения к PostgreSQL."""

import secrets
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import jwt
from starlette.datastructures import FormData

from app import auth, posts, validation
from app.errors import ApiError
from app.store import PostgresStore, duplicate_errors, fetch
from test_validation import VALID

FIELDS = {"title": "Событие", "description": "Новости", "content": "Текст"}


class UnitTests(unittest.TestCase):
    def setUp(self):
        self.store = Mock(spec=PostgresStore)
        self.key = secrets.token_bytes(32)
        state = SimpleNamespace(store=self.store, key=self.key)
        self.req = SimpleNamespace(app=SimpleNamespace(state=state), headers={})
        self.user = {"id": 7, "username": VALID["username"], "status": "active"}
        self.store.account.return_value = self.user
        self.post = dict(FIELDS, id=1, authorId=7, mainImage=None)

    def error(self, code, fn, *args):
        with self.assertRaises(ApiError) as raised:
            fn(*args)
        self.assertEqual(raised.exception.status, code)
        return raised.exception.body

    def test_registration_hashes_before_storage(self):
        self.store.register.return_value = self.user
        self.assertEqual(auth.register(self.req, FormData(VALID)), {"item": self.user})
        data, avatar = self.store.register.call_args.args
        self.assertIsNone(avatar)
        self.assertNotIn("password", data)
        self.assertTrue(auth.hasher.verify(data["password_hash"], VALID["password"]))

    def test_unique_errors_for_two_different_accounts(self):
        conn = Mock()
        conn.execute.return_value.fetchall.return_value = [
            {"username": VALID["username"], "phone": "+71234567890"},
            {"username": "other", "phone": VALID["phone"]},
        ]
        errors = duplicate_errors(conn, VALID)
        self.assertEqual(
            [(e["path"], e["code"]) for e in errors],
            [("username", "2"), ("phone", "2")],
        )

    def test_login_and_token(self):
        self.store.account.return_value = dict(
            self.user, password_hash=auth.hasher.hash(VALID["password"])
        )
        session = auth.login(self.req, VALID)
        self.assertEqual(session["roles"], ["R_USER"])
        self.req.headers["X-Auth-Token"] = session["token"]
        self.assertEqual(auth.current_user(self.req), 7)
        claims = jwt.decode(session["token"], self.key, algorithms=["HS256"])
        self.assertEqual(claims["exp"] - claims["iat"], 86400)

    def test_login_errors(self):
        self.assertIn(
            "password",
            self.error(400, auth.login, self.req, {"username": "abc"})["message"],
        )
        self.store.account.return_value = None
        self.assertEqual(
            self.error(401, auth.login, self.req, VALID)["error"],
            "Invalid credentials.",
        )

    def test_expired_invalid_and_missing_tokens(self):
        self.error(403, auth.current_user, self.req)
        expired = jwt.encode(
            {"sub": "7", "username": VALID["username"], "exp": 1},
            self.key,
            algorithm="HS256",
        )
        for token in (
            expired,
            auth.issue_token(self.user, secrets.token_bytes(32)),
            "broken",
        ):
            self.req.headers["X-Auth-Token"] = token
            self.error(403, auth.current_user, self.req)
        self.store.account.assert_not_called()

    def test_inactive_or_replaced_account(self):
        self.req.headers["X-Auth-Token"] = auth.issue_token(self.user, self.key)
        for account in (
            None,
            dict(self.user, status="inactive"),
            dict(self.user, id=8),
        ):
            self.store.account.return_value = account
            self.error(403, auth.current_user, self.req)

    def test_author_is_taken_from_session(self):
        self.store.create.return_value = self.post
        form = FormData(dict(FIELDS, authorId="999"))
        self.assertEqual(posts.create(self.req, 7, form), {"item": self.post})
        self.store.create.assert_called_once_with(7, FIELDS, None)

    def test_post_limits_and_line_breaks(self):
        for key, limit in validation.LIMITS.items():
            for value in ("  ", "д" * (limit + 1), "x\x00"):
                self.error(400, validation.post, {**FIELDS, key: value})
            value = "д" * limit
            self.assertEqual(validation.post({**FIELDS, key: value})[key], value)
        multiline = dict(FIELDS, content="Раз\r\nДва")
        self.assertEqual(validation.post(multiline)["content"], "Раз\nДва")

    def test_feed_and_detail(self):
        self.req.url_for = Mock(return_value="http://localhost/media/a.png")
        item = dict(self.post, mainImage={"id": 3, "path": "a.png"})
        self.store.feed.return_value = [item, self.post]
        self.store.get.return_value = item
        feed = posts.feed(self.req)
        self.assertEqual(feed[0], posts.detail(self.req, "1"))
        self.assertEqual(
            feed[0]["mainImage"], {"id": 3, "cdnUrl": "http://localhost/media/a.png"}
        )
        self.assertIsNone(feed[1]["mainImage"])

    def test_invalid_or_unknown_id(self):
        for value in ("-1", "0", "1.5", "", str(2**63)):
            self.error(404, posts.detail, self.req, value)
        self.store.get.assert_not_called()
        conn = Mock()
        conn.execute.return_value.fetchone.return_value = None
        self.assertEqual(
            self.error(404, fetch, conn, 1)["message"], "Такого поста не существует"
        )

    def test_author_only(self):
        conn = Mock()
        conn.execute.return_value.fetchone.return_value = self.post
        self.error(403, fetch, conn, 1, 8)
        self.assertEqual(fetch(conn, 1, 7), self.post)

    def test_edit_and_delete(self):
        invalid = FormData(dict(FIELDS, removeImage="invalid"))
        self.error(400, posts.edit, self.req, "1", 7, invalid)
        self.store.update.assert_not_called()
        self.store.update.return_value = self.post
        posts.edit(self.req, "1", 7, FormData(dict(FIELDS, removeImage="true")))
        self.store.update.assert_called_once_with(1, 7, FIELDS, None, True)
        self.assertEqual(posts.delete(self.req, "1", 7).status_code, 204)
        self.store.delete.assert_called_once_with(1, 7)


class RequestTests(unittest.IsolatedAsyncioTestCase):
    async def test_login_body(self):
        req = SimpleNamespace(headers={}, json=AsyncMock(return_value=VALID))
        self.assertEqual(await auth.login_body(req), {})
        req.json.assert_not_called()
        req.headers["content-type"] = "application/json; charset=utf-8"
        self.assertEqual(await auth.login_body(req), VALID)
        req.json.side_effect = ValueError()
        self.assertEqual(await auth.login_body(req), {})
        for body in ([], "", None):
            with self.assertRaises(ApiError) as error:
                validation.credentials(body)
            self.assertEqual(error.exception.status, 400)
