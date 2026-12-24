"""Запуск существующих сценариев Playwright с вложениями для Allure."""

from pathlib import Path
from urllib.parse import urlsplit

import allure
import pytest
from playwright.sync_api import Error as PlaywrightError

import check_frontend
import check_swagger

SCREENS = Path(".local/allure-screenshots")
STEPS = {
    "login": "Открыть форму входа",
    "login-required": "Проверить пустые поля без запроса к серверу",
    "registration-form": "Проверить пароль и календарь регистрации",
    "required-fields": "Проверить обязательные поля регистрации",
    "account-created": "Создать пользователя с аватаром",
    "duplicate": "Повторить регистрацию с тем же логином и телефоном",
    "bad-login": "Ввести неверный пароль",
    "empty": "Войти и открыть пустой блог",
    "create": "Открыть редактор по кнопке «+»",
    "empty-post": "Проверить запрет пустого поста",
    "no-photo": "Опубликовать пост без обложки",
    "ready-to-publish": "Перетащить фотографию в редактор",
    "detail": "Открыть созданный пост",
    "feed": "Проверить порядок восьми карточек в двух колонках",
    "edit": "Перейти из ленты к редактированию",
    "edit-validation": "Проверить пустой заголовок при редактировании",
    "saved-edit": "Изменить заголовок и обновить страницу",
    "confirm": "Запросить удаление поста",
    "reader-feed": "Открыть общую ленту из второго аккаунта",
    "reader": "Прочитать публикацию другого автора",
    "owner-only": "Проверить ограничение прав на редактирование",
    "after-delete": "Подтвердить удаление и проверить ленту",
    "missing": "Открыть удалённый пост по прямой ссылке",
    "denied": "Проверить доступ с недействительным токеном",
}


def snapshot(name, image):
    with allure.step(STEPS[name]):
        allure.attach(image, name=name, attachment_type=allure.attachment_type.PNG)


def run_browser(scenario):
    def checked(page, base):
        try:
            scenario(page, base)
        except Exception as error:
            # Страница ещё открыта. Не включаем заголовки запросов и параметры URL.
            info = f"{type(error).__name__}\n{urlsplit(page.url).path}\n{page.viewport_size}"
            allure.attach(info, "Страница и размер окна", allure.attachment_type.TEXT)
            try:
                private = page.locator(
                    "input, .credentials, .auth-container, .curl-command, .responses-inner"
                )
                image = page.screenshot(
                    full_page=True, mask=[private], mask_color="#303030", timeout=5000
                )
                allure.attach(image, "На момент ошибки", allure.attachment_type.PNG)
            except PlaywrightError as capture_error:
                allure.attach(
                    type(capture_error).__name__,
                    "Ошибка снимка",
                    allure.attachment_type.TEXT,
                )
            raise

    check_swagger.main(checked)


@allure.suite("Блог в Chromium")
@allure.title("Регистрация, вход, публикация и проверка прав автора · {width} px")
@pytest.mark.parametrize("width", [1440, 360])
def test_blog(width):
    SCREENS.mkdir(parents=True, exist_ok=True)
    run_browser(
        lambda page, base: check_frontend.check(page, base, width, SCREENS, snapshot)
    )


@allure.suite("Swagger UI")
@allure.title("Вход, создание, чтение, изменение и удаление поста через Swagger UI")
def test_swagger():
    run_browser(check_swagger.check_page)
