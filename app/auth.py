from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, Request
from starlette.datastructures import FormData
from starlette.exceptions import HTTPException

from . import validation
from .errors import ApiError, denied, field_error, registration_error
from .media import read_image

router = APIRouter()
hasher = PasswordHasher()
_dummy = hasher.hash(uuid4().hex)


async def form_data(request: Request):
    try:
        async with request.form(max_files=1, max_fields=12) as form:
            yield form
    except HTTPException as exc:
        if exc.status_code != 400:
            raise
        msg = "Проверьте поля и передайте не более одного файла"
        if request.url.path == "/api/registration":
            raise registration_error([field_error("form", msg)]) from exc
        raise ApiError(400, msg) from exc


Form = Annotated[FormData, Depends(form_data)]


@router.post("/api/registration")
def register(request: Request, fields: Form):
    data = validation.registration(fields)
    try:
        photo = read_image(fields.get("image"))
    except ApiError as exc:
        raise registration_error([field_error("image", exc.body["message"])]) from exc
    data["password_hash"] = hasher.hash(data.pop("password"))
    return {"item": request.app.state.store.register(data, photo)}


def issue_token(user, key):
    now = datetime.now(UTC)
    claims = {
        "sub": str(user["id"]),
        "username": user["username"],
        "iat": now,
        "exp": now + timedelta(hours=24),
        "jti": uuid4().hex,
    }
    return jwt.encode(claims, key, algorithm="HS256")


async def login_body(request: Request):
    if (
        request.headers.get("content-type", "").split(";")[0].strip().lower()
        != "application/json"
    ):
        return {}
    try:
        return await request.json()
    except ValueError:
        return {}


@router.post("/api/login")
def login(request: Request, body: Annotated[object, Depends(login_body)]):
    username, password = validation.credentials(body)
    user = request.app.state.store.account(username)
    try:
        hasher.verify(user["password_hash"] if user else _dummy, password)
    except VerifyMismatchError:
        user = None
    if not user or user["status"] != "active":
        raise ApiError(401, "", "Invalid credentials.")
    return {
        "id": user["id"],
        "username": username,
        "roles": ["R_USER"],
        "token": issue_token(user, request.app.state.key),
    }


def current_user(request: Request):
    token = request.headers.get("X-Auth-Token")
    if not token:
        raise denied()
    try:
        claims = jwt.decode(
            token,
            request.app.state.key,
            algorithms=["HS256"],
            options={"require": ["exp", "sub", "username"]},
        )
        user = request.app.state.store.account(claims["username"])
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise denied() from None
    if not user or user["status"] != "active" or str(user["id"]) != claims["sub"]:
        raise denied()
    return user["id"]
