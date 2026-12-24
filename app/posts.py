from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from . import validation
from .auth import Form, current_user
from .errors import ApiError, not_found
from .media import read_image

router = APIRouter()
User = Annotated[int, Depends(current_user)]


def serialize(request, post):
    image = post["mainImage"]
    if image:
        image = {
            "id": image["id"],
            "cdnUrl": str(request.url_for("media", path=image["path"])),
        }
    return {**post, "mainImage": image}


def valid_id(post_id):
    if not (
        post_id.isascii()
        and post_id.isdigit()
        and len(post_id) <= 19
        and 0 < int(post_id) < 2**63
    ):
        raise not_found()
    return int(post_id)


@router.post("/api/createPost")
def create(request: Request, user: User, fields: Form):
    data = validation.post(fields)
    photo = read_image(fields.get("image"))
    post = request.app.state.store.create(user, data, photo)
    return {"item": serialize(request, post)}


@router.get("/api/posts", dependencies=[Depends(current_user)])
def feed(request: Request):
    return [serialize(request, p) for p in request.app.state.store.feed()]


@router.get("/api/posts/{post_id}", dependencies=[Depends(current_user)])
def detail(request: Request, post_id: str):
    return serialize(request, request.app.state.store.get(valid_id(post_id)))


@router.put("/api/posts/{post_id}")
def edit(request: Request, post_id: str, user: User, fields: Form):
    identifier = valid_id(post_id)
    store = request.app.state.store
    store.get(identifier, user)
    data = validation.post(fields)
    photo = read_image(fields.get("image"))
    remove = fields.get("removeImage", "false")
    if remove not in ("true", "false") or (remove == "true" and photo):
        raise ApiError(400, "Выберите либо удаление, либо загрузку фотографии")
    return serialize(
        request, store.update(identifier, user, data, photo, remove == "true")
    )


@router.delete("/api/posts/{post_id}", status_code=204)
def delete(request: Request, post_id: str, user: User):
    request.app.state.store.delete(valid_id(post_id), user)
    return Response(status_code=204)
