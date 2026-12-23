
from psycopg import sql

from database.connection import get_connection


EDIT_ROLES = {
    "Администратор БД",
    "Оператор БД"
}

DELETE_ROLES = {
    "Администратор БД"
}


# Структура справочников:
# столбец, подпись, обязательность, максимальная длина

REFERENCES = {
    "Авторы": {
        "table": "авторы",
        "fields": [
            ("фамилия", "Фамилия", True, 100),
            ("имя", "Имя", True, 100),
            ("отчество", "Отчество", False, 100)
        ]
    },

    "Жанры": {
        "table": "жанры",
        "fields": [
            ("название", "Название", True, 100)
        ]
    },

    "Издательства": {
        "table": "издательства",
        "fields": [
            ("название", "Название", True, 200),
            ("город", "Город", False, 100)
        ]
    },

    "Места хранения": {
        "table": "места_хранения",
        "fields": [
            ("название", "Название", True, 150),
            ("тип_места", "Тип места", True, 50),
            ("код_места", "Код места", True, 50),
            ("описание", "Описание", False, None)
        ]
    },

    "Состояния": {
        "table": "состояния",
        "fields": [
            ("название", "Название", True, 100),
            ("описание", "Описание", False, None)
        ]
    }
}


# Таблицы, использующие справочные записи

DEPENDENCIES = {
    "авторы": [
        ("авторы_книг", "идентификатор_автора")
    ],

    "жанры": [
        ("жанры_книг", "идентификатор_жанра")
    ],

    "издательства": [
        ("книги", "идентификатор_издательства")
    ],

    "места_хранения": [
        ("экземпляры", "идентификатор_места"),
        ("перемещения", "исходное_место"),
        ("перемещения", "новое_место"),
        ("проверки_фонда", "фактическое_место")
    ],

    "состояния": [
        ("экземпляры", "идентификатор_состояния"),
        ("проверки_фонда", "фактическое_состояние")
    ]
}


def check_permission(cursor, user, allowed_roles):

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

    if not account or account["role"] not in allowed_roles:

        raise PermissionError(
            "Недостаточно прав для выполнения операции."
        )


def get_records(reference_name):

    reference = REFERENCES[reference_name]

    table = reference["table"]
    fields = reference["fields"]

    query = sql.SQL("""
        SELECT *
        FROM {}
        ORDER BY {}, "идентификатор";
    """).format(
        sql.Identifier("public", table),
        sql.Identifier(fields[0][0])
    )

    with get_connection() as connection:
        with connection.cursor() as cursor:

            cursor.execute(query)

            return cursor.fetchall()


def validate_data(reference_name, data):

    fields = REFERENCES[reference_name]["fields"]

    result = {}

    for column, label, required, max_length in fields:

        value = str(data.get(column) or "").strip()

        if required and not value:

            raise ValueError(
                f"Поле «{label}» обязательно."
            )

        if max_length and len(value) > max_length:

            raise ValueError(
                f"Поле «{label}» содержит слишком много символов."
            )

        result[column] = value or None

    return result


def write_log(cursor, user, operation, table, record_id, details):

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
        operation,
        table,
        record_id,
        details
    ))


def save_record(reference_name, data, user, record_id=None):

    reference = REFERENCES[reference_name]
    table = reference["table"]

    data = validate_data(reference_name, data)

    columns = list(data.keys())
    values = list(data.values())

    with get_connection() as connection:
        with connection.cursor() as cursor:

            check_permission(
                cursor,
                user,
                EDIT_ROLES
            )

            if record_id is None:

                # Добавление записи

                query = sql.SQL("""
                    INSERT INTO {} ({})
                    VALUES ({})
                    RETURNING "идентификатор";
                """).format(
                    sql.Identifier("public", table),

                    sql.SQL(", ").join(
                        sql.Identifier(column)
                        for column in columns
                    ),

                    sql.SQL(", ").join(
                        sql.Placeholder()
                        for _ in columns
                    )
                )

                cursor.execute(query, values)

                record_id = cursor.fetchone()[
                    "идентификатор"
                ]

                operation = "Добавление записи справочника"

                details = "; ".join(
                    f"{column}: {value or '—'}"
                    for column, value in data.items()
                )

            else:

                # Получение старых значений

                cursor.execute(
                    sql.SQL("""
                        SELECT *
                        FROM {}
                        WHERE "идентификатор" = %s
                        FOR UPDATE;
                    """).format(
                        sql.Identifier("public", table)
                    ),
                    (record_id,)
                )

                old_record = cursor.fetchone()

                if old_record is None:

                    raise ValueError(
                        "Запись справочника не найдена."
                    )

                changes = []

                for column, value in data.items():

                    if old_record[column] != value:

                        changes.append(
                            f"{column}: "
                            f"{old_record[column] or '—'} "
                            f"-> {value or '—'}"
                        )

                if not changes:
                    return record_id

                # Редактирование записи

                assignments = sql.SQL(", ").join(
                    sql.SQL("{} = %s").format(
                        sql.Identifier(column)
                    )
                    for column in columns
                )

                query = sql.SQL("""
                    UPDATE {}
                    SET {}
                    WHERE "идентификатор" = %s;
                """).format(
                    sql.Identifier("public", table),
                    assignments
                )

                cursor.execute(
                    query,
                    (*values, record_id)
                )

                operation = "Редактирование справочника"
                details = "; ".join(changes)

            # Регистрация действия в журнале

            write_log(
                cursor,
                user,
                operation,
                table,
                record_id,
                details
            )

    return record_id


def delete_record(reference_name, record_id, user):

    reference = REFERENCES[reference_name]
    table = reference["table"]

    with get_connection() as connection:
        with connection.cursor() as cursor:

            check_permission(
                cursor,
                user,
                DELETE_ROLES
            )

            # Блокируем удаляемую запись

            cursor.execute(
                sql.SQL("""
                    SELECT *
                    FROM {}
                    WHERE "идентификатор" = %s
                    FOR UPDATE;
                """).format(
                    sql.Identifier("public", table)
                ),
                (record_id,)
            )

            record = cursor.fetchone()

            if record is None:

                raise ValueError(
                    "Запись справочника не найдена."
                )

            # Проверяем использование записи
            # в других таблицах

            for related_table, related_column in DEPENDENCIES[table]:

                query = sql.SQL("""
                    SELECT EXISTS (
                        SELECT 1
                        FROM {}
                        WHERE {} = %s
                    ) AS used;
                """).format(
                    sql.Identifier(
                        "public",
                        related_table
                    ),
                    sql.Identifier(related_column)
                )

                cursor.execute(query, (record_id,))

                if cursor.fetchone()["used"]:

                    raise ValueError(
                        "Удаление невозможно: "
                        "запись используется в таблице "
                        f"«{related_table}»."
                    )

            # Удаляем только неиспользуемую запись

            cursor.execute(
                sql.SQL("""
                    DELETE FROM {}
                    WHERE "идентификатор" = %s;
                """).format(
                    sql.Identifier("public", table)
                ),
                (record_id,)
            )

            details = "; ".join(
                f"{column}: {value}"
                for column, value in record.items()
                if column != "идентификатор"
            )

            write_log(
                cursor,
                user,
                "Удаление записи справочника",
                table,
                record_id,
                details
            )
