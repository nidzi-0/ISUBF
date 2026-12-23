
from database.connection import get_connection

from security.permissions import require_access

from services.reports import export_report_csv


AUDIT_HEADERS = [
    "Идентификатор события",
    "Дата и время",
    "Сотрудник",
    "Операция",
    "Сущность",
    "Идентификатор записи",
    "Подробности"
]


ENTITY_NAMES = {
    "авторы": "Авторы",
    "авторы_книг": "Авторы книг",
    "жанры": "Жанры",
    "жанры_книг": "Жанры книг",
    "журнал_действий": "Журнал действий",
    "издательства": "Издательства",
    "книги": "Каталог книг",
    "места_хранения": "Места хранения",
    "перемещения": "Перемещения",
    "поступления": "Поступления",
    "проверки_фонда": "Проверки фонда",
    "роли": "Роли",
    "состояния": "Состояния",
    "списание": "Списание",
    "учетные_записи": "Пользователи",
    "экземпляры": "Экземпляры",
    "резервные_копии": "Резервные копии"
}


def get_audit_records(user):
    """Получение записей журнала действий."""

    with get_connection() as connection:
        with connection.cursor() as cursor:

            require_access(
                cursor,
                user,
                "Журнал действий",
                "view"
            )

            cursor.execute("""
                SELECT
                    j."идентификатор" AS id,
                    j."дата_изменения" AS date,

                    COALESCE(
                        u."логин",
                        'Система'
                    ) AS username,

                    j."операция" AS operation,
                    j."название_сущности" AS entity,
                    j."идентификатор_записи" AS record_id,
                    j."подробности" AS details

                FROM public."журнал_действий" j

                LEFT JOIN public."учетные_записи" u
                    ON u."идентификатор" =
                       j."идентификатор_пользователя"

                ORDER BY
                    j."дата_изменения" DESC,
                    j."идентификатор" DESC;
            """)

            records = cursor.fetchall()

    for record in records:

        record["entity_label"] = ENTITY_NAMES.get(
            record["entity"],
            record["entity"]
        )

    return records


def export_audit(path, records, user):
    """Экспорт отфильтрованных записей журнала."""

    with get_connection() as connection:
        with connection.cursor() as cursor:

            require_access(
                cursor,
                user,
                "Журнал действий",
                "view"
            )

    rows = [
        (
            record["id"],

            record["date"].isoformat(
                sep=" ",
                timespec="microseconds"
            ),

            record["username"],
            record["operation"],
            record["entity"],
            record["record_id"],
            record["details"]
        )
        for record in records
    ]

    export_report_csv(
        path,
        AUDIT_HEADERS,
        rows
    )
