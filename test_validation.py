"""Границы из ТЗ. Для расчёта возраста используем фиксированную дату."""

import unittest
from datetime import date

from app import validation as v
from app.errors import ApiError

TODAY = date(2026, 12, 21)
VALID = {
    "firstName": "Анна",
    "lastName": "Примерова",
    "username": "demo128",
    "phone": "+79000000000",
    "birthDay": "2000-05-15",
    "password": "Demo128!",
}


class ValidationTests(unittest.TestCase):
    def invalid(self, field, value, message):
        with self.assertRaises(ApiError) as raised:
            v.registration({**VALID, field: value}, TODAY)
        self.assertEqual(raised.exception.status, 400)
        self.assertEqual(
            raised.exception.body["message"],
            [{"message": message, "path": field, "code": "1"}],
        )

    def test_names_and_login(self):
        for key in ("firstName", "lastName", "username"):
            for n in (2, 3, 20, 21):
                with self.subTest(field=key, size=n):
                    if 3 <= n <= 20:
                        v.registration({**VALID, key: "A" * n}, TODAY)
                    else:
                        self.invalid(key, "A" * n, v.LENGTH)

    def test_username(self):
        for name in ("Иван", "abc!", "abc_", "abc ", "ab c"):
            self.invalid("username", name, v.LOGIN)

    def test_birthdays(self):
        for d in ("2008-12-21", "1925-12-22", "1926-12-21", "2000-02-29"):
            v.registration({**VALID, "birthDay": d}, TODAY)
        for d in ("2008-12-22", "1925-12-21", "2001-02-29", "2000-2-2", "2030-01-01"):
            self.invalid("birthDay", d, "Укажите верную дату рождения")

    def test_phone(self):
        for p in (
            "79000000000",
            "+7900000000",
            "+790000000000",
            "790000000000",
            "+7900000000a",
        ):
            self.invalid("phone", p, "Укажите верный номер телефона")

    def test_password(self):
        for password in ("Abc1234!", "Abc12345678!"):
            v.registration({**VALID, "password": password}, TODAY)
        for p in (
            "Abc123!",
            "Abc123456789!",
            "abc1234!",
            "ABC1234!",
            "Abcdefg!",
            "Abc12345",
        ):
            self.invalid("password", p, v.PASSWORD)

    def test_all_required(self):
        for key in v.REQUIRED:
            self.invalid(key, "  ", v.EMPTY)
        with self.assertRaises(ApiError) as raised:
            v.registration({}, TODAY)
        self.assertEqual(raised.exception.body["message"][0]["code"], "3")
