# TopTest Тимур

TopTest позволяет зарегистрироваться, войти в аккаунт и публиковать записи с фотографиями. В ветке `develope` реализован локальный API на Python и FastAPI. Операции можно проверить в Swagger UI.

**Текущий этап.** Сервер хранит аккаунты и посты в памяти одного процесса. Фотографии находятся во временной папке. После остановки сервера записи и токены теряются. PostgreSQL пока не подключена. Пользовательский интерфейс представлен макетами в Figma.

## Локальный запуск

Требуется Python 3.12. Для установки зависимостей нужен интернет. После установки Swagger UI работает локально.

Скачайте архив ветки `develope` через **Code → Download ZIP** и распакуйте его или выполните команды

```bash
git clone --branch develope https://github.com/uogdomain/TopTest-Timur.git
cd TopTest-Timur
```

**Windows.** Откройте `start.cmd` или выполните в PowerShell из папки проекта

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

**Linux и macOS.** Выполните в терминале

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

Откройте [Swagger UI](http://127.0.0.1:8000/docs). Для остановки сервера нажмите Ctrl+C. Чтобы изменить порт, скопируйте [.env.example](.env.example) в `.env` и задайте `TOPTEST_PORT`. Запускайте один процесс без автоматической перезагрузки.

## Проверка API

1. Откройте `POST /api/registration`, выберите **Try it out** и **Execute**. Оставьте пример формы или укажите свои тестовые данные. При повторной регистрации измените логин и телефон.
2. Выполните `POST /api/login` с теми же данными. Пример использует логин `demo128` и пароль `Demo128!`.
3. Скопируйте значение `token` из ответа. Нажмите **Authorize**, вставьте токен без кавычек и префикса Bearer. Swagger передаст его в заголовке `X-Auth-Token`.
4. Создайте пост, откройте ленту и укажите полученный `item.id` в запросах к отдельной записи.

| Метод | Назначение | Успех |
| --- | --- | --- |
| `GET /health` | Проверить доступность API | 200 |
| `POST /api/registration` | Создать аккаунт с аватаром или без него | 200 |
| `POST /api/login` | Получить токен на 24 часа в пределах текущего запуска | 200 |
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

Диаграммы последовательностей описывают целевой сценарий с PostgreSQL. В текущей сборке данные существуют только до остановки сервера.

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
python -m coverage run --source=app,main -m unittest -v
python -m coverage report -m --fail-under=80
```

[Результаты тестирования и покрытия](docs/coverage.md)

Для проверки через Swagger UI выполните команды ниже. Скрипт запустит собственный локальный сервер, проверит операции в Chromium и остановит сервер.

```bash
python -m pip install playwright
python -m playwright install chromium
python check_swagger.py
```

## Ветки

Ветка `main` содержит краткое описание проекта. Текущая разработка ведётся в `develope`. Для новой задачи создайте ветку от актуальной `develope`, например `git switch -c feature/post-images`. После проверки изменений откройте pull request в `develope`. Для переноса проверенной версии в `main` используйте отдельный pull request.
