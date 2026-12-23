from decimal import Decimal, InvalidOperation
from datetime import date

from database.connection import get_connection


EDIT_ROLES = {
    "Администратор БД",
    "Оператор БД"
}


def get_acquisitions(search=""):

    with get_connection() as connection:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT
                    p."идентификатор" AS id,
                    p."номер_документа" AS number,
                    p."дата_поступления" AS date,
                    p."поставщик" AS supplier,
                    p."основание_поступления" AS basis,
                    p."примечание" AS note,
                    u."логин" AS username,
                    COUNT(e."идентификатор") AS quantity

                FROM public."поступления" p

                JOIN public."учетные_записи" u
                  ON u."идентификатор" =
                     p."зарегистрировал"

                LEFT JOIN public."экземпляры" e
                  ON e."идентификатор_поступления" =
                     p."идентификатор"

                WHERE CONCAT_WS(
                    ' ',
                    p."номер_документа",
                    p."поставщик",
                    p."основание_поступления",
                    u."логин"
                ) ILIKE %s

                GROUP BY p."идентификатор", u."логин"

                ORDER BY
                    p."дата_поступления" DESC,
                    p."идентификатор" DESC;
            """, (f"%{search.strip()}%",))

            return cursor.fetchall()


def get_acquisition_items(acquisition_id):

    with get_connection() as connection:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT
                    e."инвентарный_номер" AS number,
                    b."название" AS title,
                    e."стоимость_поступления" AS price,
                    e."в_фонде" AS active

                FROM public."экземпляры" e

                JOIN public."книги" b
                  ON b."идентификатор" =
                     e."идентификатор_книги"

                WHERE e."идентификатор_поступления" = %s

                ORDER BY e."инвентарный_номер";
            """, (acquisition_id,))

            return cursor.fetchall()


def parse_price(value):

    value = str(value or "").strip().replace(",", ".")

    if not value:
        return None

    try:
        price = Decimal(value)

        if (
            not price.is_finite()
            or price < 0
            or price > Decimal("9999999999.99")
            or price != price.quantize(Decimal("0.01"))
        ):
            raise ValueError

        return price

    except (InvalidOperation, ValueError):
        raise ValueError(
            "Укажите корректную стоимость "
            "с точностью до двух знаков после запятой."
        )


def create_acquisition(data, items, user):

    number = data["number"].strip()

    if not number:
        raise ValueError("Укажите номер документа.")

    if data["date"] > date.today():
        raise ValueError(
            "Дата поступления не может быть в будущем."
        )

    if not items:
        raise ValueError(
            "Добавьте хотя бы один экземпляр."
        )

    numbers = [
        item["inventory_number"].strip()
        for item in items
    ]

    if any(not number for number in numbers):
        raise ValueError(
            "Инвентарный номер обязателен."
        )

    if len(numbers) != len(set(numbers)):
        raise ValueError(
            "Инвентарные номера не должны повторяться."
        )

    with get_connection() as connection:
        with connection.cursor() as cursor:

            # Проверка прав пользователя

            cursor.execute("""
                SELECT r."название" AS role

                FROM public."учетные_записи" u

                JOIN public."роли" r
                  ON r."идентификатор" =
                     u."идентификатор_роли"

                WHERE u."идентификатор" = %s
                  AND u."активна" = TRUE

                FOR SHARE OF u;
            """, (user["идентификатор"],))

            account = cursor.fetchone()

            if not account or account["role"] not in EDIT_ROLES:
                raise PermissionError(
                    "Недостаточно прав для регистрации поступления."
                )

            # Проверка инвентарных номеров

            cursor.execute("""
                SELECT "инвентарный_номер"
                FROM public."экземпляры"
                WHERE "инвентарный_номер" = ANY(%s);
            """, (numbers,))

            existing = cursor.fetchall()

            if existing:

                duplicate = existing[0]["инвентарный_номер"]

                raise ValueError(
                    f"Инвентарный номер {duplicate} "
                    f"уже используется."
                )

            # Создание документа поступления

            cursor.execute("""
                INSERT INTO public."поступления" (
                    "номер_документа",
                    "дата_поступления",
                    "поставщик",
                    "основание_поступления",
                    "зарегистрировал",
                    "примечание"
                )
                VALUES (%s, %s, %s, %s, %s, %s)

                RETURNING "идентификатор";
            """, (
                number,
                data["date"],
                data["supplier"].strip() or None,
                data["basis"].strip() or None,
                user["идентификатор"],
                data["note"].strip() or None
            ))

            acquisition_id = cursor.fetchone()["идентификатор"]

            # Регистрация физических экземпляров

            for item in items:

                cursor.execute("""
                    INSERT INTO public."экземпляры" (
                        "идентификатор_книги",
                        "инвентарный_номер",
                        "идентификатор_места",
                        "идентификатор_состояния",
                        "в_фонде",
                        "идентификатор_поступления",
                        "стоимость_поступления"
                    )
                    VALUES (%s, %s, %s, %s, TRUE, %s, %s);
                """, (
                    item["book_id"],
                    item["inventory_number"].strip(),
                    item["location_id"],
                    item["condition_id"],
                    acquisition_id,
                    parse_price(item["price"])
                ))

            # Регистрация действия в журнале

            details = (
                f"Документ: {number}. "
                f"Принято экземпляров: {len(items)}. "
                f"Инвентарные номера: "
                f"{', '.join(numbers)}."
            )

            cursor.execute("""
                INSERT INTO public."журнал_действий" (
                    "идентификатор_пользователя",
                    "операция",
                    "название_сущности",
                    "идентификатор_записи",
                    "подробности"
                )
                VALUES (%s, %s, %s, %s, %s);
            """, (
                user["идентификатор"],
                "Регистрация поступления",
                "поступления",
                acquisition_id,
                details
            ))

    return acquisition_id