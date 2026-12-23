
import csv

from datetime import date
from decimal import Decimal
from psycopg.rows import tuple_row

from database.connection import get_connection


READ_ROLES = {
    "Администратор безопасности",
    "Администратор БД",
    "Оператор БД"
}


REPORTS = {

    # 1. Состав библиотечного фонда

    "Состав библиотечного фонда": {
        "period": False,

        "headers": [
            "Название",
            "ISBN",
            "Издательство",
            "Год издания",
            "Всего экземпляров",
            "В фонде",
            "Списано"
        ],

        "totals": {
            4: "Всего экземпляров",
            5: "В фонде",
            6: "Списано"
        },

        "query": """
            SELECT
                b."название",
                b.isbn,
                p."название",
                b."год_издания",

                COUNT(e."идентификатор"),

                COUNT(e."идентификатор")
                    FILTER (WHERE e."в_фонде" = TRUE),

                COUNT(e."идентификатор")
                    FILTER (WHERE e."в_фонде" = FALSE)

            FROM public."книги" b

            LEFT JOIN public."издательства" p
                ON p."идентификатор" =
                   b."идентификатор_издательства"

            LEFT JOIN public."экземпляры" e
                ON e."идентификатор_книги" =
                   b."идентификатор"

            GROUP BY
                b."идентификатор",
                p."название"

            ORDER BY b."название";
        """
    },

    # 2. Физическое состояние фонда

    "Физическое состояние фонда": {
        "period": False,

        "headers": [
            "Физическое состояние",
            "Количество экземпляров"
        ],

        "totals": {
            1: "Экземпляров в фонде"
        },

        "query": """
            SELECT
                s."название",
                COUNT(e."идентификатор")

            FROM public."состояния" s

            LEFT JOIN public."экземпляры" e
                ON e."идентификатор_состояния" =
                   s."идентификатор"
                AND e."в_фонде" = TRUE

            GROUP BY s."идентификатор"

            ORDER BY COUNT(e."идентификатор") DESC,
                     s."название";
        """
    },

    # 3. Распределение по местам хранения

    "Места хранения": {
        "period": False,

        "headers": [
            "Код места",
            "Место хранения",
            "Количество экземпляров"
        ],

        "totals": {
            2: "Экземпляров в фонде"
        },

        "query": """
            SELECT
                m."код_места",
                m."название",
                COUNT(e."идентификатор")

            FROM public."места_хранения" m

            LEFT JOIN public."экземпляры" e
                ON e."идентификатор_места" =
                   m."идентификатор"
                AND e."в_фонде" = TRUE

            GROUP BY m."идентификатор"

            UNION ALL

            SELECT
                '—',
                'Не размещены',
                COUNT(*)

            FROM public."экземпляры"

            WHERE "в_фонде" = TRUE
              AND "идентификатор_места" IS NULL

            HAVING COUNT(*) > 0

            ORDER BY 3 DESC, 2;
        """
    },

    # 4. Поступления за выбранный период

    "Поступления": {
        "period": True,

        "headers": [
            "Номер документа",
            "Дата поступления",
            "Поставщик",
            "Основание",
            "Сотрудник",
            "Экземпляров",
            "Известная стоимость, руб.",
            "Без стоимости"
        ],

        "totals": {
            5: "Поступило экземпляров",
            6: "Известная стоимость, руб.",
            7: "Без сведений о стоимости"
        },

        "query": """
            SELECT
                p."номер_документа",
                p."дата_поступления",
                p."поставщик",
                p."основание_поступления",
                u."логин",

                COUNT(e."идентификатор"),

                SUM(e."стоимость_поступления"),

                COUNT(e."идентификатор")
                    FILTER (
                        WHERE e."стоимость_поступления"
                              IS NULL
                    )

            FROM public."поступления" p

            JOIN public."учетные_записи" u
                ON u."идентификатор" =
                   p."зарегистрировал"

            LEFT JOIN public."экземпляры" e
                ON e."идентификатор_поступления" =
                   p."идентификатор"

            WHERE p."дата_поступления"
                BETWEEN %s AND %s

            GROUP BY p."идентификатор", u."логин"

            ORDER BY p."дата_поступления" DESC;
        """
    },

    # 5. Перемещения за выбранный период

    "Перемещения": {
        "period": True,

        "headers": [
            "Дата и время",
            "Инвентарный номер",
            "Название книги",
            "Исходное место",
            "Новое место",
            "Сотрудник",
            "Примечание"
        ],

        "totals": {},

        "query": """
            SELECT
                p."дата_перемещения",
                e."инвентарный_номер",
                b."название",

                COALESCE(
                    old."название",
                    'Не размещён'
                ),

                new."название",
                u."логин",
                p."примечание"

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

            WHERE p."дата_перемещения" >= %s
              AND p."дата_перемещения" < (%s::date + 1)

            ORDER BY p."дата_перемещения" DESC;
        """
    },

    # 6. Результаты проверок фонда

    "Проверки фонда": {
        "period": True,

        "headers": [
            "Номер акта",
            "Дата проверки",
            "Инвентарный номер",
            "Название книги",
            "Результат",
            "Фактическое место",
            "Фактическое состояние",
            "Сотрудник",
            "Примечание"
        ],

        "totals": {},

        "query": """
            SELECT
                c."номер_документа",
                c."дата_проверки",
                e."инвентарный_номер",
                b."название",

                CASE
                    WHEN c."найден" = FALSE
                        THEN 'Не найден'

                    WHEN starts_with(
                        COALESCE(j.details, ''),
                        'Соответствует учёту.'
                    )
                        THEN 'Соответствует учёту'

                    WHEN starts_with(
                        COALESCE(j.details, ''),
                        'Есть несоответствия.'
                    )
                        THEN 'Есть несоответствия'

                    ELSE 'Найден (без сведений о сверке)'
                END,

                m."название",
                s."название",
                u."логин",
                c."примечание"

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
                ON u."идентификатор" =
                   c."проверил"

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

            WHERE c."дата_проверки"
                BETWEEN %s AND %s

            ORDER BY
                c."дата_проверки" DESC,
                c."идентификатор" DESC;
        """
    },

    # 7. Списания за выбранный период

    "Списание": {
        "period": True,

        "headers": [
            "Номер акта",
            "Дата списания",
            "Инвентарный номер",
            "Название книги",
            "Причина списания",
            "Стоимость поступления, руб.",
            "Сотрудник",
            "Примечание"
        ],

        "totals": {
            5: "Известная стоимость, руб."
        },

        "query": """
            SELECT
                w."номер_документа",
                w."дата_списания",
                e."инвентарный_номер",
                b."название",
                w."причина",
                e."стоимость_поступления",
                u."логин",
                w."примечание"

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

            WHERE w."дата_списания"
                BETWEEN %s AND %s

            ORDER BY w."дата_списания" DESC;
        """
    }
}


def get_report(report_name, user, start_date=None, end_date=None):
    """Формирование выбранного отчёта."""

    if report_name not in REPORTS:
        raise ValueError("Неизвестный вид отчёта.")

    report = REPORTS[report_name]

    if report["period"]:

        if start_date is None or end_date is None:
            raise ValueError("Укажите период отчёта.")

        if start_date > end_date:
            raise ValueError(
                "Начальная дата не может быть "
                "позже конечной."
            )

        params = (start_date, end_date)

    else:

        params = None

    with get_connection() as connection:
        with connection.cursor() as cursor:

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

            if not account or account["role"] not in READ_ROLES:
                raise PermissionError(
                    "Недостаточно прав для просмотра отчётов."
                )

        with connection.cursor(row_factory=tuple_row) as cursor:

            cursor.execute(report["query"], params)

            rows = cursor.fetchall()

    summary = {}

    for column, label in report["totals"].items():

        known_values = [
            row[column]
            for row in rows
            if row[column] is not None
        ]

        summary[label] = (
            sum(known_values)
            if known_values
            else (None if rows else 0)
        )

    if report_name == "Проверки фонда":

        for result in [
            "Соответствует учёту",
            "Есть несоответствия",
            "Не найден",
            "Найден (без сведений о сверке)"
        ]:

            summary[result] = sum(
                row[4] == result
                for row in rows
            )

    return {
        "name": report_name,
        "headers": report["headers"],
        "rows": rows,
        "summary": summary
    }


def csv_value(value):
    """Преобразование значения для безопасного CSV."""

    if value is None:
        return ""

    if isinstance(value, Decimal):
        return f"{value:.2f}".replace(".", ",")

    if isinstance(value, date):
        return value.isoformat()

    if isinstance(value, str):

        # Защита от выполнения формул при открытии CSV

        if (
            value.lstrip().startswith(("=", "+", "-", "@"))
            or value.startswith(("\t", "\r", "\n"))
        ):
            return "'" + value

    return value


def export_report_csv(path, headers, rows):
    """Сохранение отчёта в CSV."""

    with open(
        path,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.writer(
            file,
            delimiter=";"
        )

        writer.writerow(headers)

        for row in rows:

            writer.writerow([
                csv_value(value)
                for value in row
            ])
