# TopTest Тимур

TopTest позволяет зарегистрироваться, войти в аккаунт и публиковать записи с фотографиями. Сервер на FastAPI хранит аккаунты и посты в PostgreSQL, а файлы изображений на локальном диске. [Веб-интерфейс](frontend/) и Swagger UI работают на одном сервере. HTML, CSS, JavaScript и шрифт Manrope поставляются вместе с приложением. Отдельная сборка фронтенда не требуется.

[Демонстрация по шагам](docs/demo.md) · [Результаты проверок](docs/coverage.md) · [История коммитов](https://github.com/uogdomain/TopTest-Timur/commits/main/)

**Показ без интернета.** [Скачайте проект одним архивом](https://github.com/uogdomain/TopTest-Timur/archive/refs/heads/main.zip), полностью распакуйте его и откройте `Demo.html` из корня папки. В меню доступны видео с таймкодами, интерактивный Allure, PDF, Word, график и снимки проверок. Для запуска самого блога используйте [Codespaces](#github-codespaces) или локальную среду.

| Материал | Что открыть |
| --- | --- |
| Разработка и тестирование блога | [PDF](docs/materials/TopTest_report.pdf) · [Word](https://github.com/uogdomain/TopTest-Timur/raw/refs/heads/main/docs/materials/TopTest_report.docx) · Allure на стр. 8, PostgreSQL на стр. 9 |
| Связь фронтенда и бэкенда | [Запрос и ответ на одном экране](docs/materials/Frontend-Backend.png) · [Пример с кодом и SQL](docs/materials/Frontend-Backend.md) |
| Демо, 2 мин 55 с | [Скачать MP4](https://github.com/uogdomain/TopTest-Timur/raw/refs/heads/main/docs/materials/TopTest_demo.mp4) · [Время начала каждого раздела](docs/demo.md#видео) |
| Allure, 47 из 47 проверок | [Скачать ZIP](https://github.com/uogdomain/TopTest-Timur/raw/refs/heads/main/docs/materials/TopTest_Allure.zip) · [Сводка](docs/materials/Allure-overview.png) · [Журнал тестов](docs/materials/Tests.png) |
| Playwright | [Блог при 1440 px](docs/materials/Allure-E2E-1440.png) · [Пост при 360 px](docs/materials/Allure-E2E-360.png) · 48 снимков в архиве Allure |
| PostgreSQL | [Запрос](docs/posts.sql) · [Выборка до и после перезапуска](docs/materials/PostgreSQL.txt) · [Проверка по времени запуска](docs/materials/PostgreSQL.png) |
| Спринт | [Доска Jira](https://sorrow13soul.atlassian.net/jira/software/projects/TOP/boards/2) · [График сгорания](docs/materials/TopTest_burndown.png) |

В распакованном проекте отчёт открывается кнопкой **Allure** в `Demo.html` или напрямую из `docs/materials/Allure.html`. Если скачали только архив тестов, распакуйте его и откройте `index.html`. В папке `playwright` находятся снимки шагов.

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

Дождитесь сообщения `Application startup complete`. Откройте [TopTest](http://localhost:8000/). [Swagger UI](http://localhost:8000/docs) доступен по отдельному адресу. Запрос [GET /health](http://127.0.0.1:8000/health) обращается к таблицам и возвращает `{"status":"ok","database":"PostgreSQL"}`. Если база недоступна, сервер вернёт 503.

### GitHub Codespaces

В терминале Codespace из корня репозитория выполните `bash start.sh`. Скрипт использует uv и Python 3.12 внутри среды разработки. При первом запуске нужны интернет и установленный в среде Python 3 с поддержкой venv либо uv.

Откройте порт **8000** на вкладке **Ports**. Оставьте доступ приватным. По основному адресу открывается приложение, по пути `/docs` доступен Swagger. PostgreSQL запускается внутри Codespace. Перенаправлять порт базы данных не требуется.

## Веб-интерфейс

1. Выберите «Регистрация» и заполните шесть обязательных полей. Аватар можно пропустить. Нажмите «Зарегистрироваться». После создания аккаунта нажмите на ключ, чтобы увидеть данные для входа. Уйдя со страницы, повторно открыть их нельзя.
2. Войдите в аккаунт. В разделе «Блог» по адресу `/blog` отображаются публикации всех авторов. Карточки идут от новых к старым, по две в ряд на компьютере и телефоне.
3. Нажмите **+** в шапке блога или «+ Создать пост» в пустой ленте. Введите название, описание и текст. Выберите фотографию или перетащите её в область загрузки. Нажмите «Опубликовать».
4. Откроется страница `/posts/{id}`. Вернитесь в блог и откройте новую карточку. Автор может отредактировать публикацию, заменить или убрать фото и удалить пост после подтверждения.
5. Нажмите «Выйти» в блоге для завершения сеанса в этой вкладке.

[Вход и регистрация](frontend/auth.js), [лента и просмотр](frontend/blog.js), [редактор](frontend/editor.js) используют [общий клиент API](frontend/common.js). В sessionStorage вкладки сохраняются токен, идентификатор и логин. Пароль туда не записывается. Права на изменение и удаление проверяет сервер.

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

В Codespaces и Bash выполняйте команды из корня репозитория в отдельном терминале. Скрипт подготавливает зависимости через uv.

| Команда | Что показывает |
| --- | --- |
| `bash start.sh unit` | Юнит-тесты и покрытие валидации, авторизации и операций с постами |
| `bash start.sh qa` | Юнит-тесты, проверку OpenAPI, полный набор unittest, покрытие, Swagger UI и сайт в Chromium |
| `bash start.sh db` | Только чтение последних десяти постов из запущенной базы приложения |

Для браузерных проверок нужны системные библиотеки Chromium и доступ к загрузке браузера при первом запуске. Чтобы использовать уже установленный Chromium, укажите путь к нему в переменной `CHROMIUM`. Снимки сохраняются в `.local/screenshots/`.

### Ручной запуск проверок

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

Запустите проверки Swagger UI и сайта в Chromium. Каждый сценарий использует собственный сервер и временную PostgreSQL.

```bash
python -m playwright install chromium
python check_swagger.py
python check_frontend.py
```

[Сценарий Playwright](check_frontend.py) проходит регистрацию, вход и работу с публикациями на ширине 1440 и 360 пикселей. Для сохранения снимков экранов выполните `python check_frontend.py --screenshots .local/screenshots`. Данные тестовых пользователей и посты не переносятся в рабочую базу.

## Allure

Для локального отчёта запустите в Bash из корня проекта

```bash
bash start.sh allure
```

Команда использует Python 3.12, Java и Node.js с `npx`. При первом запуске нужен интернет для загрузки зависимостей, Chromium и Allure CLI. Можно указать установленный Chromium через `CHROMIUM=/путь/к/chromium bash start.sh allure`. Для запуска самого сайта Java и Node.js не требуются.

Откройте файл `.local/allure-report/index.html` в браузере. В Codespaces скачайте его через проводник VS Code. Если каталог скрыт, откройте его по пути `.local/allure-report`. Готовый HTML открывается без сервера и без установки Allure. В разделе «Тест сюиты» (Suites) откройте «Блог в Chromium», выберите ширину и разверните шаг со снимком.

[Сценарии Playwright](qa_allure.py) и тесты unittest выполняются через pytest с адаптером Allure. Тестовые серверы и PostgreSQL изолированы от рабочей базы. В отчёт входят 19 модульных тестов, 25 интеграционных, два сценария блога (1440 и 360 пикселей) и проверка Swagger UI. Вложенные проверки не прибавляются к числу тестов.

- В `.local/allure-results` находятся результаты текущего запуска. Следующий запуск обновит их.
- В `.local/allure-screenshots` сохраняются снимки шагов. При ошибке открытой страницы в отчёт также попадают снимок, путь и размер окна. Если браузер уже закрылся, сохранится диагностика ошибки.
- При падении теста команда сформирует отчёт и вернёт ненулевой код. Метрики покрытия кода измеряйте отдельно командой `bash start.sh qa`.

## Ветки

Ветка `main` содержит проверенную версию приложения. Текущая разработка ведётся в `develope`. Для новой задачи создайте ветку от актуальной `develope`, например `git switch -c feature/post-images`. После проверки изменений откройте pull request в `develope`. Для переноса проверенной версии в `main` используйте отдельный pull request.
