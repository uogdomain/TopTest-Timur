"""Данные одного запуска. Все изменения выполняются под общей блокировкой."""

from datetime import UTC, datetime
from itertools import count
from threading import RLock
from uuid import uuid4

from .errors import ApiError, field_error, not_found, registration_error


class MemoryStore:
    def __init__(self, directory):
        self.directory = directory
        self.lock = RLock()
        self.users = {}
        self.phones = set()
        self.posts = {}
        self.post_ids = count(1)
        self.image_ids = count(1)

    def _save_image(self, image):
        if image is None:
            return None
        raw, fmt = image
        filename = uuid4().hex + (".png" if fmt == "PNG" else ".jpg")
        (self.directory / filename).write_bytes(raw)
        return {"id": next(self.image_ids), "path": filename}

    def _remove_image(self, image):
        if image:
            (self.directory / image["path"]).unlink(missing_ok=True)

    def register(self, data, avatar):
        with self.lock:
            errors = []
            for key, values, label in (
                ("username", self.users, "Предоставленное имя пользователя"),
                ("phone", self.phones, "Предоставленный телефон"),
            ):
                if data[key] in values:
                    message = f'{label} "{data[key]}" не является уникальным'
                    errors.append(field_error(key, message, "2"))
            if errors:
                raise registration_error(errors)
            public = {
                "id": len(self.users) + 1,
                "username": data["username"],
                "status": "active",
            }
            self.users[data["username"]] = {
                **data,
                **public,
                "avatar": self._save_image(avatar),
            }
            self.phones.add(data["phone"])
            return public

    def account(self, username):
        with self.lock:
            user = self.users.get(username)
            return user.copy() if user else None

    def create(self, author, fields, photo):
        with self.lock:
            identifier = next(self.post_ids)
            post = {
                **fields,
                "id": identifier,
                "authorId": author,
                "createdAt": datetime.now(UTC),
                "mainImage": self._save_image(photo),
            }
            self.posts[identifier] = post
            return post

    def feed(self):
        with self.lock:
            return sorted(
                self.posts.values(),
                key=lambda p: (p["createdAt"], p["id"]),
                reverse=True,
            )

    def get(self, identifier, author=None):
        with self.lock:
            post = self.posts.get(identifier)
            if not post:
                raise not_found()
            if author is not None and post["authorId"] != author:
                raise ApiError(
                    403,
                    "Только автор может изменять или удалять пост",
                    "Доступ запрещён",
                )
            return post

    def update(self, identifier, author, fields, photo, remove):
        with self.lock:
            old = self.get(identifier, author)
            image = old["mainImage"]
            if photo or remove:
                image = self._save_image(photo)
                self._remove_image(old["mainImage"])
            updated = {**old, **fields, "mainImage": image}
            self.posts[identifier] = updated
            return updated

    def delete(self, identifier, author):
        with self.lock:
            old = self.get(identifier, author)
            self._remove_image(old["mainImage"])
            del self.posts[identifier]
