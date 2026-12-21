# TopTest Тимур

TopTest - учебное веб-приложение для публикации и просмотра записей с фотографиями. Серверная часть разрабатывается на Python с использованием FastAPI. Для хранения данных предусмотрена локальная PostgreSQL.

## Текущее состояние

В ветке `backend` подготовлен каркас серверной части с маршрутом `GET /health`. Локальный запуск каркаса ещё не проверен. Подключение PostgreSQL, регистрация, вход и операции с публикациями на данном этапе не реализованы.

## Материалы проекта

- [Спецификация OpenAPI](openapi.yaml): форматы запросов, ответов и ошибок.
- ER-диаграмма базы данных: [исходник draw.io](docs/TopTest-ER-BW.drawio) и [изображение PNG](docs/TopTest-ER-BW.png).
- [Проект в Jira](https://sorrow13soul.atlassian.net/jira/software/projects/TOP/boards/2/backlog): задачи, критерии готовности и диаграммы последовательностей PlantUML.

## API

В текущем каркасе объявлен маршрут `GET /health`. Следующие методы описаны в [OpenAPI](openapi.yaml), но пока не реализованы:

| Метод | Назначение |
| --- | --- |
| `POST /api/registration` | Регистрация пользователя |
| `POST /api/login` | Вход и получение токена |
| `POST /api/createPost` | Создание публикации |
| `GET /api/posts` | Получение ленты |
| `GET /api/posts/{post_id}` | Просмотр отдельной публикации |

## Макеты интерфейса

- [Основные макеты в Figma](https://www.figma.com/design/ZpSzxjH7EY8XRuM8SYDtYr/Untitled?node-id=8-69)
- [Макет ленты в Figma](https://www.figma.com/design/sUdhuMVYbTlwytLLlCb96D)

## Локальный запуск

Откройте корневую папку репозитория в Windows PowerShell. Создайте виртуальное окружение, установите зависимости и запустите сервер:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Для проверки откройте `http://127.0.0.1:8000/health`. Ожидаемый ответ: `{"status":"ok"}`.

Интерактивная документация доступна по адресу `http://127.0.0.1:8000/docs`. На текущем этапе в ней представлен только маршрут `/health`. Остальные методы описаны в `openapi.yaml`.