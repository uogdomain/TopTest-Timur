import os
import re
from contextlib import asynccontextmanager
from pathlib import Path

import psycopg
import uvicorn
import yaml
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from swagger_ui_bundle import swagger_ui_path

from app import auth, posts
from app.db import migrate
from app.errors import ApiError
from app.localdb import database, secret
from app.store import PostgresStore

ROOT = Path(__file__).resolve().parent
FRONTEND = ROOT / "frontend"
CONTRACT = ROOT / "openapi.yaml"


load_dotenv(ROOT / ".env")


def create_app(url=None, home=None, db_port=None):
    data = Path(home or os.getenv("TOPTEST_HOME") or ROOT / ".local").resolve()
    db_url = os.getenv("DATABASE_URL", "") if url is None else url
    port = db_port or int(os.getenv("TOPTEST_DB_PORT", "55432"))

    @asynccontextmanager
    async def lifespan(app):
        media = data / "media"
        media.mkdir(parents=True, exist_ok=True)
        with database(data, db_url, port) as dsn:
            migrate(dsn)
            app.state.store = PostgresStore(dsn, media)
            app.state.key = secret(data / "token.key")
            yield

    schema = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
    api = FastAPI(title="TopTest", docs_url=None, redoc_url=None, lifespan=lifespan)
    api.openapi = lambda: schema
    hosts = ["localhost", "127.0.0.1", "testserver", "[::1]"]
    if name := os.getenv("CODESPACE_NAME"):
        domain = os.getenv("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "app.github.dev")
        hosts.append(f"{name}-{os.getenv('TOPTEST_PORT', '8000')}.{domain}")
    api.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)
    api.mount("/assets", StaticFiles(directory=FRONTEND), name="assets")
    api.include_router(auth.router)
    api.include_router(posts.router)
    api.mount(
        "/swagger-assets", StaticFiles(directory=swagger_ui_path), name="swagger-assets"
    )

    @api.exception_handler(ApiError)
    async def on_error(request: Request, exc: ApiError):
        return JSONResponse(exc.body, status_code=exc.status)

    @api.get("/", include_in_schema=False)
    @api.get("/login", include_in_schema=False)
    @api.get("/registration", include_in_schema=False)
    @api.get("/blog", include_in_schema=False)
    @api.get("/posts/new", include_in_schema=False)
    @api.get("/posts/{post_id}", include_in_schema=False)
    @api.get("/posts/{post_id}/edit", include_in_schema=False)
    def index():
        return FileResponse(
            FRONTEND / "index.html", headers={"Cache-Control": "no-store"}
        )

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
    def health(request: Request):
        try:
            request.app.state.store.check()
        except psycopg.Error as exc:
            raise ApiError(503, "База данных недоступна") from exc
        return {"status": "ok", "database": "PostgreSQL"}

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
    port = int(os.getenv("TOPTEST_PORT", "8000"))
    print(f"Swagger UI: http://127.0.0.1:{port}/docs", flush=True)
    print(f"TopTest: http://127.0.0.1:{port}/", flush=True)
    host = "0.0.0.0" if os.getenv("CODESPACE_NAME") else "127.0.0.1"
    uvicorn.run(app, host=host, port=port)
