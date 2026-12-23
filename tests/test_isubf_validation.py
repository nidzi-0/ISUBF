
import csv

from decimal import Decimal

import pytest

from security.passwords import (
    hash_password,
    verify_password
)

from services.users import validate_password
from services.acquisitions import parse_price
from services.references import validate_data

from services.reports import (
    csv_value,
    export_report_csv
)


TEST_PASSWORD = "Test-password-2026!"


# ==========================================
# ХЭШИРОВАНИЕ ПАРОЛЕЙ
# ==========================================

def test_password_hash():

    hashed = hash_password(TEST_PASSWORD)

    assert hashed != TEST_PASSWORD
    assert hashed.startswith("$argon2id$")


def test_correct_password():

    hashed = hash_password(TEST_PASSWORD)

    assert verify_password(
        TEST_PASSWORD,
        hashed
    )


def test_wrong_password():

    hashed = hash_password(TEST_PASSWORD)

    assert not verify_password(
        "Wrong-password-2026!",
        hashed
    )


def test_password_salt():

    first = hash_password(TEST_PASSWORD)
    second = hash_password(TEST_PASSWORD)

    assert first != second

    assert verify_password(
        TEST_PASSWORD,
        first
    )

    assert verify_password(
        TEST_PASSWORD,
        second
    )


def test_invalid_hash():

    assert not verify_password(
        TEST_PASSWORD,
        "invalid_hash"
    )


# ==========================================
# ПОЛИТИКА ПАРОЛЕЙ
# ==========================================

@pytest.mark.parametrize(
    "password",
    [
        "",
        "123",
        "12345678901",
        " " * 12,
        "a" * 257
    ]
)
def test_invalid_password(password):

    with pytest.raises(ValueError):

        validate_password(password)


@pytest.mark.parametrize(
    "password",
    [
        "abcdefghijkl",
        TEST_PASSWORD,
        "a" * 256
    ]
)
def test_valid_password(password):

    validate_password(password)


# ==========================================
# СТОИМОСТЬ ПОСТУПЛЕНИЯ
# ==========================================

@pytest.mark.parametrize(
    "value,expected",
    [
        ("450", Decimal("450")),
        ("450.50", Decimal("450.50")),
        ("450,50", Decimal("450.50")),
        ("0", Decimal("0")),
        ("", None)
    ]
)
def test_valid_price(value, expected):

    assert parse_price(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "-100",
        "abc",
        "NaN",
        "Infinity",
        "100.123",
        "10000000000"
    ]
)
def test_invalid_price(value):

    with pytest.raises(ValueError):

        parse_price(value)


# ==========================================
# ПРОВЕРКА СПРАВОЧНИКОВ
# ==========================================

def test_author_validation():

    result = validate_data(
        "Авторы",
        {
            "фамилия": " Беляев ",
            "имя": "Александр",
            "отчество": "Романович"
        }
    )

    assert result["фамилия"] == "Беляев"
    assert result["имя"] == "Александр"


def test_author_without_patronymic():

    result = validate_data(
        "Авторы",
        {
            "фамилия": "Автор",
            "имя": "Имя",
            "отчество": ""
        }
    )

    assert result["отчество"] is None


def test_empty_author_name():

    with pytest.raises(ValueError):

        validate_data(
            "Авторы",
            {
                "фамилия": "Автор",
                "имя": ""
            }
        )


def test_empty_genre():

    with pytest.raises(ValueError):

        validate_data(
            "Жанры",
            {"название": ""}
        )


def test_long_genre_name():

    with pytest.raises(ValueError):

        validate_data(
            "Жанры",
            {"название": "а" * 101}
        )


def test_storage_without_code():

    with pytest.raises(ValueError):

        validate_data(
            "Места хранения",
            {
                "название": "Стеллаж",
                "тип_места": "Стеллаж",
                "код_места": ""
            }
        )


# ==========================================
# БЕЗОПАСНОСТЬ ЭКСПОРТА CSV
# ==========================================

@pytest.mark.parametrize(
    "value",
    [
        "=1+1",
        "+1+1",
        "-1+1",
        "@SUM(A1:A2)",
        "  =1+1"
    ]
)
def test_csv_formula_protection(value):

    assert csv_value(value).startswith("'")


def test_csv_regular_text():

    assert csv_value(
        "Война и мир"
    ) == "Война и мир"


def test_csv_decimal():

    assert csv_value(
        Decimal("450.50")
    ) == "450,50"


def test_csv_null():

    assert csv_value(None) == ""


def test_csv_export(tmp_path):

    path = tmp_path / "report.csv"

    headers = [
        "Название",
        "Количество",
        "Стоимость"
    ]

    rows = [
        ("Дубровский", 2, Decimal("900.00"))
    ]

    export_report_csv(
        path, headers, rows
    )

    assert path.is_file()

    with path.open(
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.reader(
            file,
            delimiter=";"
        )

        result = list(reader)

    assert result == [
        headers,
        ["Дубровский", "2", "900,00"]
    ]
