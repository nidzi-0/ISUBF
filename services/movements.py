
from database.connection import get_connection


EDIT_ROLES = {
    "Администратор БД",
    "Оператор БД"
}


def get_movements(search=""):
    """Получение истории перемещений экземпляров."""

    with get_connection() as connection:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT
                    p."идентификатор" AS id,
                    e."инвентарный_номер" AS number,
                    b."название" AS title,

                    COALESCE(
                        old."название",
                        'Не размещён'
                    ) AS old_location,

                    new."название" AS new_location,
                    p."дата_перемещения" AS date,
                    u."логин" AS username,
                    p."примечание" AS note

                FROM public."перемещения" p

                JOIN public."экземпляры" e
                  ON e."идентификатор" =
                     p."идентификатор_экземпляра"

                JOIN public."книги" b
                  ON b."идентификатор" =
                     e."идентификатор_книги"

                LEFT JOIN public."места_хранения" old
                  ON old."идентификатор" =
                     p."исходное_место"

                JOIN public."места_хранения" new
                  ON new."идентификатор" =
                     p."новое_место"

                JOIN public."учетные_записи" u
                  ON u."идентификатор" =
                     p."переместил"

                WHERE CONCAT_WS(
                    ' ',
                    e."инвентарный_номер",
                    b."название",
                    old."название",
                    new."название",
                    u."логин",
                    p."примечание"
                ) ILIKE %s

                ORDER BY
                    p."дата_перемещения" DESC,
                    p."идентификатор" DESC;

            """, (f"%{search.strip()}%",))

            return cursor.fetchall()


def create_movement(
    copy_id,
    expected_location_id,
    new_location_id,
    note,
    user
):
    """Регистрация перемещения экземпляра."""

    if copy_id is None:
        raise ValueError("Выберите экземпляр.")

    if new_location_id is None:
        raise ValueError("Выберите новое место хранения.")

    note = note.strip() or None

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
                    "Недостаточно прав для перемещения."
                )

            # Получение текущего места хранения
            # и блокировка экземпляра на время операции

            cursor.execute("""
                SELECT
                    e."инвентарный_номер" AS number,
                    e."в_фонде" AS active,
                    e."идентификатор_места" AS location_id,
                    m."название" AS location

                FROM public."экземпляры" e

                LEFT JOIN public."места_хранения" m
                  ON m."идентификатор" =
                     e."идентификатор_места"

                WHERE e."идентификатор" = %s

                FOR UPDATE OF e;

            """, (copy_id,))

            record = cursor.fetchone()

            if record is None:
                raise ValueError("Экземпляр не найден.")

            if not record["active"]:
                raise ValueError(
                    "Списанный экземпляр нельзя перемещать."
                )

            old_location_id = record["location_id"]

            # Защита от изменения данных другим сотрудником

            if old_location_id != expected_location_id:
                raise ValueError(
                    "Место хранения уже изменилось. "
                    "Закройте форму и обновите данные."
                )

            if old_location_id == new_location_id:
                raise ValueError(
                    "Исходное и новое места хранения совпадают."
                )

            # Проверка нового места хранения

            cursor.execute("""
                SELECT "название" AS name
                FROM public."места_хранения"
                WHERE "идентификатор" = %s;

            """, (new_location_id,))

            new_location = cursor.fetchone()

            if new_location is None:
                raise ValueError(
                    "Новое место хранения не найдено."
                )

            # Создание записи о перемещении

            cursor.execute("""
                INSERT INTO public."перемещения" (
                    "идентификатор_экземпляра",
                    "исходное_место",
                    "новое_место",
                    "переместил",
                    "примечание"
                )
                VALUES (%s, %s, %s, %s, %s)

                RETURNING "идентификатор";

            """, (
                copy_id,
                old_location_id,
                new_location_id,
                user["идентификатор"],
                note
            ))

            movement_id = cursor.fetchone()["идентификатор"]

            # Обновление текущего места экземпляра

            cursor.execute("""
                UPDATE public."экземпляры"

                SET "идентификатор_места" = %s

                WHERE "идентификатор" = %s;

            """, (
                new_location_id,
                copy_id
            ))

            # Регистрация действия в журнале

            old_name = record["location"] or "Не размещён"
            new_name = new_location["name"]

            details = (
                f"Экземпляр {record['number']}. "
                f"Перемещение: {old_name} -> {new_name}."
            )

            if note:
                details += f" Причина: {note}"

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
                "Перемещение экземпляра",
                "перемещения",
                movement_id,
                details
            ))

    return movement_id
