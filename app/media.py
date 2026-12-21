from io import BytesIO
from pathlib import Path

from PIL import Image
from starlette.datastructures import UploadFile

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
