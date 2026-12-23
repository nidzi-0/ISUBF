
from database.connection import get_connection


EDIT_ROLES = {
    "Администратор БД",
    "Оператор БД"
}


def get_withdrawals(search=""):
    """Получение истории списаний."""

    with get_connection() as connection:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT
                    w."идентификатор" AS id,
                    w."номер_документа" AS number,
                    w."дата_списания" AS date,

                    e."инвентарный_номер" AS inventory_number,
                    b."название" AS title,

                    w."причина" AS reason,
                    u."логин" AS username,
                    w."примечание" AS note,
                    e."стоимость_поступления" AS price

                FROM public."списание" w

                JOIN public."экземпляры" e
                  ON e."идентификатор" =
                     w."идентификатор_экземпляра"

                JOIN public."книги" b
                  ON b."идентификатор" =
                     e."идентификатор_книги"

                JOIN public."учетные_записи" u
                  ON u."идентификатор" =
                     w."оформил_списание"

                WHERE CONCAT_WS(
                    ' ',
                    w."номер_документа",
                    e."инвентарный_номер",
                    b."название",
                    w."причина",
                    u."логин",
                    w."примечание"
                ) ILIKE %s

                ORDER BY
                    w."дата_списания" DESC,
                    w."идентификатор" DESC;

            """, (f"%{search.strip()}%",))

            return cursor.fetchall()


def create_withdrawal(data, user):
    """Оформление списания экземпляра."""

    document = data["number"].strip()
    reason = data["reason"].strip()
    note = data["note"].strip() or None
    copy_id = data["copy_id"]

    if not document:
        raise ValueError("Укажите номер акта списания.")

    if len(document) > 100:
        raise ValueError("Слишком длинный номер документа.")

    if copy_id is None:
        raise ValueError("Выберите экземпляр.")

    if not reason:
        raise ValueError("Укажите причину списания.")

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
                    "Недостаточно прав для списания."
                )

            # Проверяем экземпляр и блокируем запись

            cursor.execute("""
                SELECT
                    e."инвентарный_номер" AS number,
                    e."в_фонде" AS active,
                    e."идентификатор_места" AS location_id,
                    b."название" AS title,
                    m."название" AS location,
                    s."название" AS condition,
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

                WHERE e."идентификатор" = %s

                FOR UPDATE OF e;

            """, (copy_id,))

            record = cursor.fetchone()

            if record is None:
                raise ValueError("Экземпляр не найден.")

            if not record["active"]:
                raise ValueError(
                    "Данный экземпляр уже исключён из фонда."
                )

            # Проверяем отсутствие предыдущего списания

            cursor.execute("""
                SELECT "идентификатор"
                FROM public."списание"
                WHERE "идентификатор_экземпляра" = %s;

            """, (copy_id,))

            if cursor.fetchone() is not None:
                raise ValueError(
                    "Экземпляр уже был списан."
                )

            # Получаем текущую дату сервера

            cursor.execute("""
                SELECT CURRENT_DATE AS today;
            """)

            withdrawal_date = cursor.fetchone()["today"]

            if (
                record["acquisition_date"] is not None
                and withdrawal_date < record["acquisition_date"]
            ):
                raise ValueError(
                    "Дата списания не может быть "
                    "раньше даты поступления."
                )

            # Создаём запись о списании

            cursor.execute("""
                INSERT INTO public."списание" (
                    "идентификатор_экземпляра",
                    "номер_документа",
                    "дата_списания",
                    "причина",
                    "оформил_списание",
                    "примечание"
                )
                VALUES (%s, %s, %s, %s, %s, %s)

                RETURNING "идентификатор";

            """, (
                copy_id,
                document,
                withdrawal_date,
                reason,
                user["идентификатор"],
                note
            ))

            withdrawal_id = cursor.fetchone()["идентификатор"]

            # Исключаем экземпляр из действующего фонда

            cursor.execute("""
                UPDATE public."экземпляры"

                SET
                    "в_фонде" = FALSE,
                    "идентификатор_места" = NULL

                WHERE "идентификатор" = %s;

            """, (copy_id,))

            # Регистрация действия в журнале

            old_location = record["location"] or "Не размещён"

            details = (
                f"Экземпляр {record['number']}. "
                f"Книга: {record['title']}. "
                f"Акт: {document}. "
                f"Последнее место: {old_location}. "
                f"Состояние: {record['condition']}. "
                f"Причина списания: {reason}."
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
                "Списание экземпляра",
                "списание",
                withdrawal_id,
                details
            ))

    return withdrawal_id
