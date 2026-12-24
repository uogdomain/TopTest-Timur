import logging
from contextlib import contextmanager
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from PIL import Image
from starlette.datastructures import UploadFile

from .db import connect
from .errors import ApiError

MAX_SIZE = 2 * 1024 * 1024
FORMAT_ERROR = "Только jpg, jpeg, png"


def read_image(upload):
    if upload is None or upload == "":
        return None
    if not isinstance(upload, UploadFile):
        raise ApiError(400, FORMAT_ERROR)
    raw = upload.file.read(MAX_SIZE + 1)
    if len(raw) > MAX_SIZE:
        raise ApiError(400, "Максимальный размер 2Mb")
    ext = Path(upload.filename or "").suffix.lower()
    expected = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG"}.get(ext)
    if not expected:
        raise ApiError(400, FORMAT_ERROR)
    try:
        with Image.open(BytesIO(raw), formats=[expected]) as im:
            if im.width * im.height > 24_000_000:
                raise ApiError(400, "Слишком большое разрешение фотографии")
            im.verify()
        with Image.open(BytesIO(raw), formats=[expected]) as im:
            im.load()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise ApiError(400, FORMAT_ERROR) from None
    return raw, expected


@dataclass
class Changes:
    directory: Path
    added: Path | None = None
    removed: Path | None = None

    def add(self, conn, photo):
        if photo is None:
            return None
        raw, fmt = photo
        name = uuid4().hex + (".png" if fmt == "PNG" else ".jpg")
        self.added = self.directory / name
        self.added.write_bytes(raw)
        row = conn.execute(
            "INSERT INTO images(local_path,mime_type,size_bytes) VALUES(%s,%s,%s) RETURNING id",
            (name, Image.MIME[fmt], len(raw)),
        ).fetchone()
        return row["id"]

    def discard(self, conn, image_id):
        if image_id is None:
            return
        row = conn.execute(
            """
            DELETE FROM images WHERE id=%s
              AND NOT EXISTS (SELECT 1 FROM posts WHERE main_image_id=images.id)
              AND NOT EXISTS (SELECT 1 FROM users WHERE avatar_id=images.id)
            RETURNING local_path
        """,
            (image_id,),
        ).fetchone()
        if row:
            self.removed = self.directory / Path(row["local_path"]).name


@contextmanager
def transaction(state):
    changes = Changes(state.directory)
    try:
        with connect(state.url) as conn:
            yield conn, changes
    except Exception:
        if changes.added:
            changes.added.unlink(missing_ok=True)
        raise
    # Старый файл можно удалить лишь после фиксации транзакции.
    if changes.removed:
        try:
            changes.removed.unlink(missing_ok=True)
        except OSError:
            logging.getLogger(__name__).exception(
                "Не удалось удалить прежнее изображение"
            )
