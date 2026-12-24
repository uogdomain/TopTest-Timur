"""Проверка интерфейса в Chromium с изолированной PostgreSQL."""

import argparse
from base64 import b64decode, b64encode
from pathlib import Path

from playwright.sync_api import expect

from check_swagger import main
from test_validation import VALID


def landscape(page, variant):
    """Тестовая PNG-обложка, без запросов к внешним сервисам."""
    encoded = page.evaluate(
        """n => {
        const canvas = document.createElement('canvas');
        canvas.width = 1200; canvas.height = 600;
        const c = canvas.getContext('2d');
        c.fillStyle = ['#bcbcbc','#e4e4e4','#a0a0a0','#cdcdcd'][n%4];
        c.fillRect(0,0,1200,600);
        c.fillStyle = n%2 ? '#141414' : 'white';
        c.beginPath(); c.arc(n%3 ? 340 : 840,175,104,0,Math.PI*2); c.fill();
        ['#888','#535353','#303030','#121212'].forEach((color,i) => {
            const x = (n*270 + i*490 + 290)%1140;
            const y = 135 + 88*i;
            c.fillStyle = color;
            c.beginPath(); c.moveTo(-500,600); c.lineTo(x,y);
            c.lineTo(1700,600); c.fill();
        });
        return canvas.toDataURL().split(',')[1];
    }""",
        variant,
    )
    return {
        "name": "mountains.png",
        "mimeType": "image/png",
        "buffer": b64decode(encoded),
    }


def check(page, base, width, directory, on_shot=None):
    page.set_viewport_size({"width": width, "height": 960 if width > 360 else 800})
    page.set_default_timeout(10000)
    errors, requests = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: requests.append((r.method, r.url)))
    loc = page.locator

    def shot(name):
        page.evaluate("document.fonts.ready")
        page.evaluate("Promise.all(Array.from(document.images, img=>img.decode()))")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), name
        assert not errors, errors
        if directory:
            path = directory / f"{name}-{width}.png"
            image = page.screenshot(
                path=path,
                full_page=True,
                mask_color="#303030",
                mask=[loc("#phone, #password, .credentials")]
                if name in {"duplicate", "bad-login"}
                else [],
            )
            if on_shot:
                on_shot(name, image)

    def fill(**data):
        for key, value in data.items():
            loc("#" + key).fill(value)

    def submit():
        loc("button[type=submit]").click()

    def login():
        fill(username=VALID["username"], password=VALID["password"])
        submit()
        page.wait_for_url(base + "/blog")

    def check_password():
        eye = loc(".eye")
        expect(eye).to_have_count(1)
        fill(password="Example1!")
        for kind in ("text", "password"):
            eye.click()
            expect(loc("#password")).to_have_attribute("type", kind)
            expect(loc(".eye")).to_have_count(1)
        fill(password="")

    def check_calendar():
        date = loc("#birthDay")
        # Count successful calls to the browser's real picker, including clicks away from the icon.
        date.evaluate("""el => {
            const show = el.showPicker.bind(el);
            el.showPicker = () => { show(); el.dataset.opened = 'yes'; };
        }""")
        date.click()
        expect(date).to_have_attribute("data-opened", "yes")
        page.keyboard.press("Escape")
        date.fill("2000-02-29")
        expect(date).to_have_value("2000-02-29")
        date.fill("")

    page.goto(base + "/")
    loc("#username").wait_for()
    shot("login")
    check_password()
    submit()
    expect(loc("#username-error")).to_have_text("Поле не может быть пустым")
    expect(loc("#password-error")).to_have_text("Поле не может быть пустым")
    fill(username="AB", password="x")
    submit()
    expect(loc("#username-error")).to_contain_text("не менее 3")
    fill(password="")
    fill(username="абв")
    expect(loc(".error:visible")).to_have_count(0)
    submit()
    expect(loc(".error:visible")).to_have_count(2)
    assert ("POST", base + "/api/login") not in requests
    expect(loc("#username-error")).to_contain_text("латинских букв")
    fill(username="", password="")
    submit()
    shot("login-required")
    page.get_by_role("link", name="Регистрация", exact=True).click()
    loc("#birthDay").wait_for()
    check_password()
    check_calendar()
    shot("registration-form")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    submit()
    expect(loc(".error:visible")).to_have_count(6)
    shot("required-fields")
    fill(**VALID)
    fill(birthDay="2020-05-01", phone="100", password="abc")
    submit()
    expect(loc(".error:visible")).to_have_count(3)
    fill(**VALID)
    loc("input[type=file]").set_input_files(landscape(page, 1))
    submit()
    loc(".key").wait_for()
    expect(loc(".credentials")).to_be_empty()
    expect(loc(".credentials")).to_be_hidden()
    assert not any(value in loc("body").inner_text() for value in VALID.values())
    shot("account-created")
    loc(".key").click()
    expect(loc(".credentials")).to_contain_text(VALID["password"])
    loc("a.button").click()
    assert VALID["password"] not in page.evaluate(
        "JSON.stringify([localStorage,sessionStorage,history.state])"
    )
    page.goto(base + "/registration")
    fill(**VALID)
    submit()
    expect(loc("#username-error")).to_contain_text("уникальным")
    expect(loc("#phone-error")).to_contain_text("уникальным")
    shot("duplicate")
    loc("a[href='/login']").click()
    fill(username=VALID["username"], password="wrong")
    submit()
    expect(loc(".result")).to_have_text("Проверьте логин и пароль")
    shot("bad-login")
    page.route("**/api/login", lambda r: r.fulfill(status=503, body="offline"), times=1)
    submit()
    expect(loc(".result")).to_have_text("Ошибка. Попробуйте еще раз позже")
    login()
    loc(".empty").wait_for()
    expect(loc("h1")).to_have_text("Блог")
    for selector in ("nav .add", ".empty a"):
        plus = loc(selector + " span")
        expect(plus).to_be_visible()
        expect(plus).to_have_text("+")
        expect(loc(selector)).to_have_attribute("href", "/posts/new")
    shot("empty")
    loc(".empty a").click()
    expect(loc("#title")).to_be_visible()
    loc("nav a").last.click()
    loc(".empty").wait_for()
    loc(".add").click()
    loc("#content").wait_for()
    shot("create")
    submit()
    expect(loc(".result")).to_have_text("Невозможно создать пустой пост")
    shot("empty-post")
    for key, limit in (("title", 40), ("description", 100), ("content", 1000)):
        field = loc("#" + key)
        field.fill("а" * limit)
        field.press("b")
        expect(field).to_have_value("а" * limit)
        expect(loc("#" + key + "-error")).to_have_text(f"{limit} символов максимум")
        field.fill("")
        field.evaluate(
            """(el,n)=>{
            const d=new DataTransfer();
            d.setData('text/plain','Я'.repeat(n+1));
            el.dispatchEvent(new ClipboardEvent('paste',{clipboardData:d,cancelable:true}));
        }""",
            limit,
        )
        expect(field).to_have_value("Я" * limit)
    upload = loc("input[type=file]")
    photo = landscape(page, 0)
    upload.set_input_files({**photo, "name": "bad.gif"})
    expect(loc(".error:visible").last).to_have_text("Только jpg, jpeg, png")
    upload.set_input_files({**photo, "buffer": bytes(2097153)})
    expect(loc(".error:visible").last).to_have_text("Максимальный размер 2Mb")
    upload.set_input_files(photo)
    loc(".remove").click()
    expect(loc(".thumb img")).to_have_count(0)
    text = "Мы вышли до рассвета. На подъёме было слышно только шаги по гравию. А когда солнце поднялось над хребтом, все остановились и молча смотрели, как тень уходит из долины."
    fill(
        title="Записки из поездки",
        description="Дневник",
        content="<b>Текст</b>" + "а" * 250,
    )
    submit()
    expect(loc("article .cover")).to_have_text("Без фотографии")
    expect(loc(".content b")).to_have_count(0)
    shot("no-photo")
    first_url = page.url
    token = page.evaluate("JSON.parse(sessionStorage.toptest).token")
    headers = {"X-Auth-Token": token}
    for i, title in enumerate(
        [
            "Первый снег",
            "По дороге домой",
            "Линия хребта",
            "За перевалом",
            "До рассвета",
            "Последний свет",
        ]
    ):
        response = page.request.post(
            base + "/api/createPost",
            headers=headers,
            multipart={
                "title": title,
                "description": "Поход",
                "content": text,
                "image": landscape(page, i + 1),
            },
        )
        assert response.ok
    page.goto(base + "/posts/new")
    fill(title="Тишина на высоте", description="Рассвет в горах", content=text)
    loc(".upload").evaluate(
        """async (el,url)=>{
        const d=new DataTransfer();
        const b=await (await fetch(url)).blob();
        d.items.add(new File([b],'photo.png',{type:b.type}));
        el.dispatchEvent(new DragEvent('drop',{dataTransfer:d,cancelable:true}));
    }""",
        "data:image/png;base64," + b64encode(photo["buffer"]).decode(),
    )
    loc(".thumb img").wait_for()
    shot("ready-to-publish")
    requests.clear()
    submit()
    loc("article").wait_for()
    assert not any(url.startswith(base + "/api/posts") for _, url in requests)
    url = page.url
    expect(loc(".content")).to_have_text(text)
    shot("detail")
    page.reload()
    expect(loc(".content")).to_have_text(text)
    loc("nav a").first.click()
    expect(loc(".card")).to_have_count(8)
    expect(loc(".card").first).to_have_text("Тишина на высоте")
    assert (
        loc(".card").nth(0).bounding_box()["y"]
        == loc(".card").nth(1).bounding_box()["y"]
    )
    assert page.evaluate("document.documentElement.scrollHeight > innerHeight")
    shot("feed")
    loc(".card").last.scroll_into_view_if_needed()
    assert page.evaluate("window.scrollY > 0")
    expect(loc(".card").last.locator(".cover")).to_have_text("Без фотографии")
    loc(".card").last.click()
    expect(loc("article h1")).to_have_text("Записки из поездки")
    assert page.url == first_url
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.goto(base + "/blog")
    loc(".card").first.click()
    assert page.url == url
    loc(".actions a").click()
    expect(loc("#title")).to_have_value("Тишина на высоте")
    shot("edit")
    old_src = loc(".thumb img").get_attribute("src")
    fill(title="")
    submit()
    expect(loc("#title-error")).to_have_text("Это значение не должно быть пустым")
    shot("edit-validation")
    fill(title="Склоны в тумане")
    submit()
    expect(loc("article img")).to_have_attribute("src", old_src)
    page.reload()
    expect(loc("article h1")).to_have_text("Склоны в тумане")
    shot("saved-edit")
    expect(loc("article img")).to_have_attribute("src", old_src)
    loc(".actions a").click()
    fill(title="Утро над озером")
    upload.set_input_files({**photo, "buffer": b"invalid"})
    submit()
    expect(loc(".error:visible")).to_have_text("Только jpg, jpeg, png")
    loc(".remove").click()
    expect(loc(".thumb img")).to_have_attribute("src", old_src)
    upload.set_input_files(landscape(page, 3))
    submit()
    expect(loc("article h1")).to_have_text("Утро над озером")
    loc("article img").wait_for()
    assert loc("article img").get_attribute("src") != old_src
    loc(".actions a").click()
    loc(".remove").click()
    submit()
    expect(loc("article .cover")).to_have_text("Без фотографии")
    page.goto(base + "/blog")
    expect(loc(".card").first).to_contain_text("Утро над озером")
    loc(".card").first.click()
    loc("article > .actions button").click()
    shot("confirm")
    loc("dialog .link").click()
    assert not any(method == "DELETE" for method, _ in requests)
    loc("nav a").first.click()
    loc("nav button").click()
    page.goto(base + "/registration")
    fill(**{**VALID, "username": "reader", "phone": "+79000000001"})
    submit()
    loc("a.button").click()
    fill(username="reader", password=VALID["password"])
    submit()
    page.wait_for_url(base + "/blog")
    expect(loc(".card")).to_have_count(8)
    expect(loc(".card").first).to_contain_text("Утро над озером")
    shot("reader-feed")
    loc(".card").first.click()
    loc("article").wait_for()
    assert page.url == url
    shot("reader")
    print(f"{width}px: второй пользователь открыл пост автора из ленты", flush=True)
    expect(loc(".actions")).to_have_count(0)
    page.goto(url + "/edit")
    expect(loc("h1")).to_contain_text("Только автор")
    shot("owner-only")
    page.goto(base + "/posts/new")
    fill(
        title="Горная тропа",
        description="Маршрут",
        content="Путь к перевалу начался у озера.",
    )
    submit()
    expect(loc("article h1")).to_have_text("Горная тропа")
    second_url = page.url
    page.evaluate("sessionStorage.clear()")
    page.goto(base + "/login")
    login()
    expect(loc(".card")).to_have_count(9)
    expect(loc(".card").first).to_contain_text("Горная тропа")
    loc(".card").first.click()
    expect(loc("article h1")).to_have_text("Горная тропа")
    assert page.url == second_url
    expect(loc(".actions")).to_have_count(0)
    page.goto(url)
    loc("article > .actions button").click()
    loc("dialog .button").click()
    expect(loc(".card")).to_have_count(8)
    expect(page.get_by_text("Утро над озером")).to_have_count(0)
    shot("after-delete")
    page.goto(url)
    expect(loc("h1")).to_have_text("Такого поста не существует")
    shot("missing")
    page.evaluate("sessionStorage.clear()")
    page.goto(second_url)
    expect(loc("h1")).to_have_text("Необходимо авторизоваться")
    page.evaluate("sessionStorage.toptest=JSON.stringify({token:'expired'})")
    page.goto(url)
    expect(loc("h1")).to_have_text("Необходимо авторизоваться")
    shot("denied")
    assert not errors, errors
    print(f"Chromium {width}px OK", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshots", type=Path)
    folder = parser.parse_args().screenshots
    for width in (1440, 360):
        main(lambda page, base, size=width: check(page, base, size, folder))
