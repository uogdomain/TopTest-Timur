"""Хранилище TopTest. Каждая операция записи использует одну транзакцию."""

from .db import connect
from .errors import ApiError, field_error, not_found, registration_error
from .media import transaction

SELECT_POST = """
    SELECT p.id, p.title, p.description, p.content, p.author_id AS "authorId",
           p.created_at AS "createdAt",
           CASE WHEN i.id IS NOT NULL THEN
               json_build_object('id', i.id, 'path', i.local_path)
           END AS "mainImage"
      FROM posts p LEFT JOIN images i ON i.id=p.main_image_id
"""


def fetch(conn, identifier, author=None, *, lock=False):
    query = SELECT_POST + " WHERE p.id=%s"
    if lock:
        query += " FOR UPDATE OF p"
    row = conn.execute(query, (identifier,)).fetchone()
    if not row:
        raise not_found()
    if author is not None and row["authorId"] != author:
        raise ApiError(
            403, "Только автор может изменять или удалять пост", "Доступ запрещён"
        )
    return row


def duplicate_errors(conn, data):
    rows = conn.execute(
        "SELECT username,phone FROM users WHERE username=%s OR phone=%s",
        (data["username"], data["phone"]),
    ).fetchall()
    errors = []
    for key, label in (
        ("username", "Предоставленное имя пользователя"),
        ("phone", "Предоставленный телефон"),
    ):
        if any(row[key] == data[key] for row in rows):
            message = f'{label} "{data[key]}" не является уникальным'
            errors.append(field_error(key, message, "2"))
    return errors


class PostgresStore:
    def __init__(self, url, directory):
        self.url = url
        self.directory = directory

    def check(self):
        with connect(self.url) as conn:
            conn.execute("SELECT id FROM users LIMIT 0")
            conn.execute(SELECT_POST + " LIMIT 0")

    def register(self, data, avatar):
        with transaction(self) as (conn, files):
            row = conn.execute(
                """
                INSERT INTO users (username, phone, first_name, last_name,
                                   birth_day, password_hash, avatar_id)
                VALUES (%(username)s, %(phone)s, %(firstName)s, %(lastName)s,
                        %(birthDay)s, %(password_hash)s, %(avatar)s)
                ON CONFLICT DO NOTHING RETURNING id, username, status
                """,
                {**data, "avatar": files.add(conn, avatar)},
            ).fetchone()
            if not row:
                raise registration_error(duplicate_errors(conn, data))
            return row

    def account(self, username):
        with connect(self.url) as conn:
            return conn.execute(
                "SELECT id, username, password_hash, status, avatar_id FROM users WHERE username=%s",
                (username,),
            ).fetchone()

    def create(self, author, fields, photo):
        with transaction(self) as (conn, files):
            row = conn.execute(
                """
                INSERT INTO posts(author_id, title, description, content, main_image_id)
                VALUES(%(author)s, %(title)s, %(description)s, %(content)s, %(image)s)
                RETURNING id
                """,
                {**fields, "author": author, "image": files.add(conn, photo)},
            ).fetchone()
            return fetch(conn, row["id"])

    def feed(self):
        with connect(self.url) as conn:
            return conn.execute(
                SELECT_POST + " ORDER BY p.created_at DESC, p.id DESC"
            ).fetchall()

    def get(self, identifier, author=None):
        with connect(self.url) as conn:
            return fetch(conn, identifier, author)

    def update(self, identifier, author, fields, photo, remove):
        with transaction(self) as (conn, files):
            old = fetch(conn, identifier, author, lock=True)["mainImage"]
            previous = old["id"] if old else None
            image = files.add(conn, photo) if photo or remove else previous
            conn.execute(
                """
                UPDATE posts SET title=%(title)s, description=%(description)s,
                    content=%(content)s, main_image_id=%(image)s WHERE id=%(id)s
                """,
                {**fields, "id": identifier, "image": image},
            )
            if image != previous:
                files.discard(conn, previous)
            return fetch(conn, identifier)

    def delete(self, identifier, author):
        with transaction(self) as (conn, files):
            old = fetch(conn, identifier, author, lock=True)["mainImage"]
            conn.execute("DELETE FROM posts WHERE id=%s", (identifier,))
            if old:
                files.discard(conn, old["id"])
