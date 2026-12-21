import os
import re
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn
import yaml
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from swagger_ui_bundle import swagger_ui_path

from app import auth, posts
from app.errors import ApiError
from app.store import MemoryStore

ROOT = Path(__file__).resolve().parent
CONTRACT = ROOT / "openapi.yaml"


@asynccontextmanager
async def lifespan(app):
    with TemporaryDirectory(prefix="toptest-") as directory:
        app.state.store = MemoryStore(Path(directory))
        app.state.key = secrets.token_bytes(32)
        yield


def create_app():
    schema = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
    api = FastAPI(title="TopTest", docs_url=None, redoc_url=None, lifespan=lifespan)
    api.openapi = lambda: schema
    api.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["localhost", "127.0.0.1", "testserver", "[::1]"],
    )
    api.include_router(auth.router)
    api.include_router(posts.router)
    api.mount(
        "/swagger-assets", StaticFiles(directory=swagger_ui_path), name="swagger-assets"
    )

    @api.exception_handler(ApiError)
    async def on_error(request: Request, exc: ApiError):
        return JSONResponse(exc.body, status_code=exc.status)

    @api.get("/", include_in_schema=False)
    def home():
        return RedirectResponse("/docs")

    @api.get("/docs", include_in_schema=False)
    def docs():
        return get_swagger_ui_html(
            openapi_url="/openapi.json",
            title="TopTest | Swagger UI",
            swagger_js_url="/swagger-assets/swagger-ui-bundle.js",
            swagger_css_url="/swagger-assets/swagger-ui.css",
            swagger_favicon_url="/swagger-assets/favicon-32x32.png",
            swagger_ui_parameters={
                "validatorUrl": None,
                "displayRequestDuration": True,
                "defaultModelsExpandDepth": -1,
            },
        )

    @api.get("/openapi.yaml", include_in_schema=False)
    def openapi():
        return FileResponse(CONTRACT, media_type="application/yaml")

    @api.get("/health")
    def health():
        return {"status": "ok"}

    @api.get("/media/{path}", name="media", include_in_schema=False)
    def media(request: Request, path: str):
        if not re.fullmatch(r"[a-f0-9]{32}\.(jpg|png)", path):
            raise ApiError(404, "Фотография не найдена")
        file = request.app.state.store.directory / path
        if not file.is_file():
            raise ApiError(404, "Фотография не найдена")
        return FileResponse(
            file,
            headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"},
        )

    return api


app = create_app()
if __name__ == "__main__":
    load_dotenv(ROOT / ".env")
    port = int(os.getenv("TOPTEST_PORT", "8000"))
    print(f"Swagger UI: http://127.0.0.1:{port}/docs", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=port)
