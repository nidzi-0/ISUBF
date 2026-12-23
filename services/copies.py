from database.connection import get_connection


EDIT_ROLES = {
    "Администратор БД",
    "Оператор БД"
}


def get_copies(copy_id=None):
    """Получение сведений о физических экземплярах."""

    query = """
        SELECT
            e."идентификатор" AS id,
            e."инвентарный_номер" AS inventory_number,
            b."название" AS title,

            COALESCE((
                SELECT STRING_AGG(
                    CONCAT_WS(
                        ' ',
                        a."фамилия",
                        a."имя",
                        a."отчество"
                    ),
                    ', ' ORDER BY a."фамилия"
                )
                FROM public."авторы_книг" ab
                JOIN public."авторы" a
                  ON a."идентификатор" =
                     ab."идентификатор_автора"
                WHERE ab."идентификатор_книги" =
                      b."идентификатор"
            ), '') AS authors,

            e."идентификатор_места" AS location_id,
            m."название" AS location,
            m."код_места" AS location_code,

            e."идентификатор_состояния" AS condition_id,
            s."название" AS condition,

            e."в_фонде" AS active,
            e."стоимость_поступления" AS price,
            e."примечание" AS note,
            e."дата_создания" AS created_at,

            p."номер_документа" AS document_number,
            p."дата_поступления" AS acquisition_date

        FROM public."экземпляры" e

        JOIN public."книги" b
          ON b."идентификатор" =
             e."идентификатор_книги"

        JOIN public."состояния" s
          ON s."идентификатор" =
             e."идентификатор_состояния"

        LEFT JOIN public."места_хранения" m
          ON m."идентификатор" =
             e."идентификатор_места"

        LEFT JOIN public."поступления" p
          ON p."идентификатор" =
             e."идентификатор_поступления"
    """

    params = ()

    if copy_id is not None:
        query += ' WHERE e."идентификатор" = %s'
        params = (copy_id,)

    query += ' ORDER BY e."инвентарный_номер"'

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, params)
            return cursor.fetchall()


def get_copy(copy_id):
    """Получение карточки одного экземпляра."""

    records = get_copies(copy_id)

    return records[0] if records else None


def get_references():
    """Получение справочников для фильтров."""

    with get_connection() as connection:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT
                    "идентификатор" AS id,
                    "название" AS name
                FROM public."состояния"
                ORDER BY name;
            """)

            conditions = cursor.fetchall()

            cursor.execute("""
                SELECT
                    "идентификатор" AS id,
                    "название" AS name,
                    "код_места" AS code
                FROM public."места_хранения"
                ORDER BY name;
            """)

            locations = cursor.fetchall()

    return {
        "conditions": conditions,
        "locations": locations
    }


def update_copy(copy_id, condition_id, note, user):
    """Изменение состояния и примечания экземпляра."""

    if condition_id is None:
        raise ValueError("Укажите состояние экземпляра.")

    note = note.strip() or None

    with get_connection() as connection:
        with connection.cursor() as cursor:

            # Проверка действующей роли сотрудника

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
                    "Недостаточно прав для редактирования."
                )

            # Проверка существования экземпляра
            # и блокировка записи на время операции

            cursor.execute("""
                SELECT
                    e."инвентарный_номер" AS number,
                    e."в_фонде" AS active,
                    e."примечание" AS note,
                    e."идентификатор_состояния" AS condition_id,
                    s."название" AS condition

                FROM public."экземпляры" e

                JOIN public."состояния" s
                  ON s."идентификатор" =
                     e."идентификатор_состояния"

                WHERE e."идентификатор" = %s

                FOR UPDATE OF e;
            """, (copy_id,))

            old_copy = cursor.fetchone()

            if old_copy is None:
                raise ValueError("Экземпляр не найден.")

            if not old_copy["active"]:
                raise ValueError(
                    "Списанный экземпляр нельзя редактировать."
                )

            cursor.execute("""
                SELECT "название" AS name
                FROM public."состояния"
                WHERE "идентификатор" = %s;
            """, (condition_id,))

            condition = cursor.fetchone()

            if condition is None:
                raise ValueError("Состояние не найдено.")

            # Если сведения не изменились

            if (
                old_copy["condition_id"] == condition_id
                and old_copy["note"] == note
            ):
                return

            # Обновление экземпляра

            cursor.execute("""
                UPDATE public."экземпляры"
                SET
                    "идентификатор_состояния" = %s,
                    "примечание" = %s
                WHERE "идентификатор" = %s;
            """, (
                condition_id,
                note,
                copy_id
            ))

            details = (
                f"Экземпляр {old_copy['number']}. "
                f"Состояние: {old_copy['condition']} "
                f"-> {condition['name']}."
            )

            if old_copy["note"] != note:
                details += " Изменено примечание."

            # Регистрация действия в журнале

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
                "Редактирование экземпляра",
                "экземпляры",
                copy_id,
                details
            ))