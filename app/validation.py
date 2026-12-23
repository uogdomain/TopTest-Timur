import re
import string
from datetime import date

from .errors import ApiError, field_error, registration_error

REQUIRED = ("firstName", "lastName", "username", "phone", "birthDay", "password")
LIMITS = {"title": 40, "description": 100, "content": 1000}
EMPTY = "Это значение не должно быть пустым"
LENGTH = "Значение не должно быть менее 3 и более 20 символов"
LOGIN = "Неправильный логин. Может состоять только из латинских букв и цифр, без спецсимволов"
PASSWORD = "Пароль от 8 до 12 символов, обязательно буква латиницы, цифра, спецсимвол, буквы в разном регистре"


def value(fields, key):
    raw = fields.get(key)
    if not isinstance(raw, str) or not raw.strip():
        return ""
    if key == "content":
        raw = raw.replace("\r\n", "\n").replace("\r", "\n")
        return raw if raw.replace("\n", "").isprintable() else ""
    if not raw.isprintable():
        return ""
    return raw.strip() if key in ("firstName", "lastName") else raw


def valid_password(s):
    groups = (
        string.ascii_lowercase,
        string.ascii_uppercase,
        string.digits,
        string.punctuation,
    )
    return 8 <= len(s) <= 12 and all(any(c in group for c in s) for group in groups)


def valid_age(s, today):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", s):
        return False
    try:
        born = date.fromisoformat(s)
    except ValueError:
        return False
    age = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
    return 18 <= age <= 100


def registration(fields, today=None):
    data = {k: value(fields, k) for k in REQUIRED}
    if not any(data.values()) and not fields.get("image"):
        raise registration_error([field_error("form", EMPTY, "3")])
    errors = []
    for key, s in data.items():
        if not s:
            errors.append(field_error(key, EMPTY))
        elif key in REQUIRED[:3] and not 3 <= len(s) <= 20:
            errors.append(field_error(key, LENGTH))
        elif key == "username" and not re.fullmatch("[a-zA-Z0-9]+", s):
            errors.append(field_error(key, LOGIN))
        elif key == "phone" and not re.fullmatch(r"[+][0-9]{11}", s):
            errors.append(field_error(key, "Укажите верный номер телефона"))
        elif key == "birthDay" and not valid_age(s, today or date.today()):
            errors.append(field_error(key, "Укажите верную дату рождения"))
        elif key == "password" and not valid_password(s):
            errors.append(field_error(key, PASSWORD))
    if errors:
        raise registration_error(errors)
    return data


def credentials(body):
    if not isinstance(body, dict):
        body = {}
    missing = [k for k in ("password", "username") if not value(body, k)]
    if missing:
        keys = " | ".join(f'"{key}"' for key in missing)
        raise ApiError(400, f"The key {keys} must be provided.", "critical")
    return value(body, "username"), value(body, "password")


def post(fields):
    result = {}
    for key, limit in LIMITS.items():
        entry = value(fields, key)
        if not entry:
            raise ApiError(400, "Невозможно создать пост, заполните поля")
        if len(entry) > limit:
            raise ApiError(400, f"{limit} символов максимум")
        result[key] = entry
    return result
