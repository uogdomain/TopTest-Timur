"""Запуск PostgreSQL из wheel pgserver без системной установки."""

import os
import secrets
import subprocess
from contextlib import contextmanager
from importlib.util import find_spec
from pathlib import Path

import psycopg


def secret(path: Path):
    if not path.exists():
        with path.open("x", encoding="ascii") as out:
            path.chmod(0o600)
            out.write(secrets.token_hex(32) + "\n")
    value = path.read_text(encoding="ascii").strip()
    if len(value) < 32:
        raise ValueError(f"Проверьте локальный ключ {path.name}")
    return value


@contextmanager
def database(home: Path, url: str = "", port: int = 55432):
    if url:
        yield url
        return
    home.mkdir(parents=True, exist_ok=True)
    spec = find_spec("pgserver")
    if not spec:
        raise RuntimeError("Установите requirements.txt или задайте DATABASE_URL")
    binary = Path(spec.origin).parent / "pginstall" / "bin"
    data = home / "pgdata"
    pwfile = home / "db.key"
    password = secret(pwfile)
    suffix = ".exe" if os.name == "nt" else ""
    ctl = [str(binary / ("pg_ctl" + suffix)), "-D", str(data)]
    if not (data / "PG_VERSION").exists():
        subprocess.run(
            [
                str(binary / ("initdb" + suffix)),
                "-D",
                str(data),
                "-U",
                "postgres",
                "-A",
                "scram-sha-256",
                "--pwfile",
                str(pwfile),
                "--encoding=UTF8",
                "--locale=C",
            ],
            check=True,
        )
    running = (
        subprocess.run(
            ctl + ["status"], check=False, stdout=subprocess.DEVNULL
        ).returncode
        == 0
    )
    if not running:
        options = f"-h 127.0.0.1 -p {int(port)}"
        if os.name != "nt":
            options += " -c unix_socket_directories=''"
        subprocess.run(
            ctl + ["-l", str(home / "postgres.log"), "-o", options, "-w", "start"],
            check=True,
        )
    try:
        # Только инициализация кластера требует административного подключения.
        addr = f"127.0.0.1:{port}"
        app_pw = secret(home / "app.key")
        with psycopg.connect(
            f"postgresql://postgres:{password}@{addr}/postgres", autocommit=True
        ) as db:
            if not db.execute(
                "SELECT 1 FROM pg_roles WHERE rolname='toptest'"
            ).fetchone():
                db.execute(
                    psycopg.sql.SQL("CREATE ROLE toptest LOGIN PASSWORD {}").format(
                        psycopg.sql.Literal(app_pw)
                    )
                )
            if not db.execute(
                "SELECT 1 FROM pg_database WHERE datname='toptest'"
            ).fetchone():
                db.execute("CREATE DATABASE toptest OWNER toptest")
        yield f"postgresql://toptest:{app_pw}@{addr}/toptest"
    finally:
        if not running:
            subprocess.run(ctl + ["-m", "fast", "-w", "stop"], check=True)
