
from datetime import date

from database.connection import get_connection


EDIT_ROLES = {
    "Администратор БД",
    "Оператор БД"
}


def get_checks():

    with get_connection() as connection:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT
                    c."идентификатор" AS id,
                    c."номер_документа" AS number,
                    c."дата_проверки" AS date,

                    e."инвентарный_номер" AS inventory_number,
                    b."название" AS title,

                    c."найден" AS found,

                    m."название" AS actual_location,
                    s."название" AS actual_condition,

                    u."логин" AS username,
                    c."примечание" AS note,

                    j.details AS comparison

                FROM public."проверки_фонда" c

                JOIN public."экземпляры" e
                  ON e."идентификатор" =
                     c."идентификатор_экземпляра"

                JOIN public."книги" b
                  ON b."идентификатор" =
                     e."идентификатор_книги"

                LEFT JOIN public."места_хранения" m
                  ON m."идентификатор" =
                     c."фактическое_место"

                LEFT JOIN public."состояния" s
                  ON s."идентификатор" =
                     c."фактическое_состояние"

                JOIN public."учетные_записи" u
                  ON u."идентификатор" = c."проверил"

                LEFT JOIN LATERAL (
                    SELECT a."подробности" AS details
                    FROM public."журнал_действий" a
                    WHERE a."название_сущности" =
                          'проверки_фонда'
                      AND a."операция" = 'Проверка экземпляра'
                      AND a."идентификатор_записи" =
                          c."идентификатор"
                    ORDER BY a."идентификатор" DESC
                    LIMIT 1
                ) j ON TRUE

                ORDER BY c."дата_проверки" DESC,
                         c."идентификатор" DESC;
            """)

            records = cursor.fetchall()

    for record in records:

        comparison = record["comparison"] or ""

        if not record["found"]:

            record["result"] = "Не найден"

        elif comparison.startswith("Соответствует учёту."):

            record["result"] = "Соответствует учёту"

        elif comparison.startswith("Есть несоответствия."):

            record["result"] = "Есть несоответствия"

        else:

            record["result"] = "Найден (без сведений о сверке)"

    return records


def create_check(data, user):

    document = data["number"].strip()

    if not document:
        raise ValueError("Укажите номер акта проверки.")

    if len(document) > 100:
        raise ValueError("Слишком длинный номер документа.")

    if data["copy_id"] is None:
        raise ValueError("Выберите экземпляр.")

    found = data["found"]

    if type(found) is not bool:
        raise ValueError("Укажите результат проверки.")

    actual_location = data["actual_location_id"]
    actual_condition = data["actual_condition_id"]

    if found:

        if actual_location is None or actual_condition is None:
            raise ValueError(
                "Укажите фактическое место и состояние."
            )

    else:

        if actual_location is not None or actual_condition is not None:
            raise ValueError(
                "Для отсутствующего экземпляра нельзя "
                "указывать фактическое место и состояние."
            )

    with get_connection() as connection:
        with connection.cursor() as cursor:

            # Проверка прав сотрудника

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
                    "Недостаточно прав для проведения проверки."
                )

            # Получение учётных сведений экземпляра

            cursor.execute("""
                SELECT
                    e."инвентарный_номер" AS number,
                    e."в_фонде" AS active,

                    e."идентификатор_места" AS location_id,
                    e."идентификатор_состояния" AS condition_id,

                    m."название" AS location,
                    s."название" AS condition

                FROM public."экземпляры" e

                LEFT JOIN public."места_хранения" m
                  ON m."идентификатор" =
                     e."идентификатор_места"

                JOIN public."состояния" s
                  ON s."идентификатор" =
                     e."идентификатор_состояния"

                WHERE e."идентификатор" = %s

                FOR UPDATE OF e;
            """, (data["copy_id"],))

            record = cursor.fetchone()

            if record is None:
                raise ValueError("Экземпляр не найден в БД.")

            if not record["active"]:
                raise ValueError(
                    "Списанный экземпляр нельзя проверять."
                )

            # Проверка актуальности сведений

            if (
                record["location_id"] !=
                data["expected_location_id"]

                or record["condition_id"] !=
                data["expected_condition_id"]
            ):
                raise ValueError(
                    "Учётные данные изменились. "
                    "Закройте форму и начните проверку заново."
                )

            expected_location_name = (
                record["location"] or "Не размещён"
            )

            expected_condition_name = record["condition"]

            actual_location_name = "Не установлено"
            actual_condition_name = "Не установлено"

            discrepancies = []

            if found:

                cursor.execute("""
                    SELECT "название" AS name
                    FROM public."места_хранения"
                    WHERE "идентификатор" = %s;
                """, (actual_location,))

                location = cursor.fetchone()

                if location is None:
                    raise ValueError(
                        "Место хранения не найдено."
                    )

                actual_location_name = location["name"]

                cursor.execute("""
                    SELECT "название" AS name
                    FROM public."состояния"
                    WHERE "идентификатор" = %s;
                """, (actual_condition,))

                condition = cursor.fetchone()

                if condition is None:
                    raise ValueError("Состояние не найдено.")

                actual_condition_name = condition["name"]

                if actual_location != record["location_id"]:

                    discrepancies.append(
                        "Несоответствие места хранения"
                    )

                if actual_condition != record["condition_id"]:

                    discrepancies.append(
                        "Несоответствие физического состояния"
                    )

                result = (
                    "Есть несоответствия"
                    if discrepancies
                    else "Соответствует учёту"
                )

            else:

                result = "Не найден"

            # Сохранение результата проверки

            cursor.execute("""
                INSERT INTO public."проверки_фонда" (
                    "идентификатор_экземпляра",
                    "номер_документа",
                    "дата_проверки",
                    "проверил",
                    "найден",
                    "фактическое_место",
                    "фактическое_состояние",
                    "примечание"
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)

                RETURNING "идентификатор";
            """, (
                data["copy_id"],
                document,
                date.today(),
                user["идентификатор"],
                found,
                actual_location,
                actual_condition,
                data["note"].strip() or None
            ))

            check_id = cursor.fetchone()["идентификатор"]

            # Сохранение результатов сверки в журнале

            details = (
                f"{result}. "
                f"Экземпляр: {record['number']}. "
                f"Акт: {document}. "
                f"Учётное место: {expected_location_name}. "
                f"Фактическое место: {actual_location_name}. "
                f"Учётное состояние: {expected_condition_name}. "
                f"Фактическое состояние: {actual_condition_name}."
            )

            if discrepancies:
                details += " " + "; ".join(discrepancies) + "."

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
                "Проверка экземпляра",
                "проверки_фонда",
                check_id,
                details
            ))

    return result
