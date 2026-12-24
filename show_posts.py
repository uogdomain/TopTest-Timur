"""Показать последние публикации в запущенной PostgreSQL. Только чтение."""

import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
QUERY = (ROOT / "docs" / "posts.sql").read_text(encoding="utf-8").strip()


def select_posts(conn):
    with conn.transaction():
        conn.execute("SET TRANSACTION READ ONLY")
        return conn.execute(QUERY).fetchall()


def main():
    load_dotenv(ROOT / ".env")
    home = Path(os.getenv("TOPTEST_HOME") or ROOT / ".local")
    url = os.getenv("DATABASE_URL")
    if url:
        conn = psycopg.connect(url, connect_timeout=5)
    else:
        conn = psycopg.connect(
            host="127.0.0.1",
            port=int(os.getenv("TOPTEST_DB_PORT", "55432")),
            dbname="toptest",
            user="toptest",
            password=(home / "app.key").read_text(encoding="ascii").strip(),
            connect_timeout=5,
        )
    with conn:
        rows = select_posts(conn)
        print(f"PostgreSQL {conn.info.server_version // 10000} · {conn.info.dbname}")
        print(QUERY)
        print()
        print("  ID   Автор   Фото   Опубликовано (Омск)   Название")
        for post, title, author, image, timestamp in rows:
            print(f"{post:4} {author:7} {image or '—':>6}   {timestamp}   {title!r}")
        if not rows:
            print("Лента пуста. Создайте пост и повторите запрос.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, psycopg.Error):
        raise SystemExit(
            "Проверьте запуск сервера, настройки PostgreSQL и доступ к таблицам."
        ) from None
