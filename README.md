# TopTest Тимур

TopTest позволяет зарегистрироваться, войти в аккаунт и публиковать записи с фотографиями. Сервер на FastAPI хранит аккаунты и посты в PostgreSQL, а файлы изображений на локальном диске. Все операции доступны в Swagger UI. Пользовательский интерфейс представлен макетами в Figma.

## Локальный запуск

Требуется Python 3.12 x64. Устанавливайте зависимости от имени обычного пользователя. При первой установке нужен интернет. Пакеты включают сервер PostgreSQL 16 и файлы Swagger UI.

Скачайте архив ветки `main` через **Code → Download ZIP** и распакуйте его в доступный для записи каталог или выполните команды

```bash
git clone https://github.com/uogdomain/TopTest-Timur.git
cd TopTest-Timur
```

**Windows.** Откройте `start.cmd` или выполните в PowerShell из папки проекта

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

**Linux x64.** Выполните в терминале

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

Дождитесь сообщения `Application startup complete`. Откройте [Swagger UI](http://127.0.0.1:8000/docs). Запрос [GET /health](http://127.0.0.1:8000/health) обращается к таблицам и возвращает `{"status":"ok","database":"PostgreSQL"}`. Если база недоступна, сервер вернёт 503.

## PostgreSQL и файлы

При первом запуске приложение создаёт локальную базу `toptest`, отдельную роль `toptest` и применяет [миграции](migrations/001_initial.sql). Таблица `schema_migrations` хранит список применённых файлов. На следующих запусках выполняются только новые миграции.

| Каталог или файл | Назначение |
| --- | --- |
| `.local/pgdata/` | PostgreSQL, включая таблицы `users`, `posts` и `images` |
| `.local/media/` | Аватары и фотографии публикаций |
| `.local/app.key` | Пароль роли `toptest` для локального подключения |
| `.local/db.key`, `.local/token.key` | Пароль администратора локальной БД и ключ подписи токенов |
| `.local/postgres.log` | Журнал PostgreSQL |

Запускайте приложение в одном процессе. Для остановки нажмите **Ctrl+C** и дождитесь завершения работы. При повторном запуске из той же папки аккаунты, публикации, фотографии и действующие токены сохранятся. Не удаляйте `.local` и не публикуйте её содержимое.

По умолчанию API слушает `127.0.0.1:8000`, PostgreSQL доступна по адресу `127.0.0.1:55432`. Если порт занят, скопируйте [.env.example](.env.example) в `.env` и укажите свободный порт в `TOPTEST_PORT` или `TOPTEST_DB_PORT`. Для подключения через pgAdmin во время работы приложения используйте параметры БД и пароль из `.local/app.key`.

Если PostgreSQL уже установлена, можно задать `DATABASE_URL` в `.env`. Используйте отдельную пустую базу и роль с правами создания таблиц. В этом режиме приложение применит миграции и оставит управление сервером БД пользователю.

## Проверка API

1. Откройте `POST /api/registration`, выберите **Try it out** и **Execute**. Оставьте пример формы или укажите свои тестовые данные. При повторной регистрации измените логин и телефон.
2. Выполните `POST /api/login` с теми же данными. Пример использует логин `demo128` и пароль `Demo128!`.
3. Скопируйте значение `token` из ответа. Нажмите **Authorize**, вставьте токен без кавычек и префикса Bearer. Swagger передаст его в заголовке `X-Auth-Token`.
4. Создайте пост, откройте ленту и укажите полученный `item.id` в запросах к отдельной записи.
5. Остановите и снова запустите приложение. Войдите в созданный аккаунт и откройте ленту. Проверьте текст записи и фотографию по ссылке из поля `mainImage.cdnUrl`.

| Метод | Назначение | Успех |
| --- | --- | --- |
| `GET /health` | Проверить доступ к PostgreSQL | 200 |
| `POST /api/registration` | Создать аккаунт с аватаром или без него | 200 |
| `POST /api/login` | Получить токен на 24 часа | 200 |
| `POST /api/createPost` | Опубликовать запись | 200 |
| `GET /api/posts` | Получить ленту от новых постов к старым | 200 |
| `GET /api/posts/{post_id}` | Открыть публикацию | 200 |
| `PUT /api/posts/{post_id}` | Изменить свой пост | 200 |
| `DELETE /api/posts/{post_id}` | Удалить свой пост | 204 |

Заголовок ограничен 40 символами, описание 100, текст 1000. Фотография необязательна. Поддерживаются PNG, JPG и JPEG до 2 МБ. Для изменения передайте все три текстовых поля. Если новый файл не выбран, обложка сохранится. Для удаления обложки укажите `removeImage=true`.

Проектное решение для полного CRUD по пункту 7 ТЗ закреплено в [TOP-51](https://sorrow13soul.atlassian.net/browse/TOP-51). Читать ленту могут авторизованные пользователи. Изменять и удалять запись может только автор.

Ошибки входных данных возвращают 400, неверная пара логина и пароля даёт 401, отсутствие доступа даёт 403. Запрос отсутствующего поста с действующим токеном возвращает 404.

## Материалы проекта

- [OpenAPI](openapi.yaml) и [правила регистрации](docs/registration.md)
- [Бэклог Jira](https://sorrow13soul.atlassian.net/jira/software/projects/TOP/boards/2/backlog)
- [Основные макеты в Figma](https://www.figma.com/design/ZpSzxjH7EY8XRuM8SYDtYr/Untitled?node-id=8-69) и [макет ленты](https://www.figma.com/design/sUdhuMVYbTlwytLLlCb96D)
- [ER-диаграмма PostgreSQL](docs/TopTest-ER-BW.png) и [исходник draw.io](docs/TopTest-ER-BW.drawio)

Диаграммы последовательностей показывают обработку запросов от клиента до базы данных.

| Сценарий | Схема | Исходник |
| --- | --- | --- |
| Регистрация | [PNG](docs/registration.png) | [PlantUML](docs/registration.puml) |
| Вход | [PNG](docs/login.png) | [PlantUML](docs/login.puml) |
| Создание поста | [PNG](docs/createPost.png) | [PlantUML](docs/createPost.puml) |
| Лента | [PNG](docs/posts.png) | [PlantUML](docs/posts.puml) |
| Страница поста | [PNG](docs/post.png) | [PlantUML](docs/post.puml) |

## Автоматические проверки

Активируйте виртуальное окружение. В Windows PowerShell используйте `.\.venv\Scripts\Activate.ps1`. Если запуск сценариев ограничен, замените `python` в командах ниже на `.\.venv\Scripts\python.exe`.

```bash
python -m pip install -r requirements-dev.txt
python -m openapi_spec_validator openapi.yaml
python -m coverage run --source=app -m unittest -v test_validation test_unit
python -m coverage report -m app/auth.py app/posts.py app/validation.py
python -m coverage run --source=app,main -m unittest -v
python -m coverage report -m --fail-under=80
```

Первый запуск измеряет покрытие трёх модулей юнит-тестами. Второй включает проверки API на отдельной временной PostgreSQL. Тестовые данные изолированы от рабочей базы.

[Результаты тестирования и покрытия](docs/coverage.md)

Для проверки через Swagger UI выполните команды ниже. Скрипт запустит собственный локальный сервер, проверит операции в Chromium и остановит сервер.

```bash
python -m pip install playwright
python -m playwright install chromium
python check_swagger.py
```

## Ветки

Ветка `main` содержит проверенную версию бэкенда. Текущая разработка ведётся в `develope`. Для новой задачи создайте ветку от актуальной `develope`, например `git switch -c feature/post-images`. После проверки изменений откройте pull request в `develope`. Для переноса проверенной версии в `main` используйте отдельный pull request.
