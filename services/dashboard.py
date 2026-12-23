from database.connection import get_connection


def get_dashboard_statistics():
    """Получение общей статистики библиотечного фонда."""

    with get_connection() as connection:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT
                    (SELECT COUNT(*)
                     FROM public."книги") AS books,

                    COUNT(*) AS copies,

                    COUNT(*) FILTER (
                        WHERE "в_фонде" = TRUE
                    ) AS active_copies,

                    COUNT(*) FILTER (
                        WHERE "в_фонде" = FALSE
                    ) AS withdrawn_copies

                FROM public."экземпляры";
            """)

            statistics = cursor.fetchone()

            cursor.execute("""
                SELECT
                    s."название" AS name,
                    COUNT(*) AS amount
                FROM public."экземпляры" AS e

                JOIN public."состояния" AS s
                    ON e."идентификатор_состояния" =
                       s."идентификатор"

                WHERE e."в_фонде" = TRUE

                GROUP BY s."идентификатор", s."название"
                ORDER BY amount DESC;
            """)

            conditions = cursor.fetchall()

            cursor.execute("""
                SELECT
                    COALESCE(
                        m."название",
                        'Не размещены'
                    ) AS name,

                    COUNT(*) AS amount

                FROM public."экземпляры" AS e

                LEFT JOIN public."места_хранения" AS m
                    ON e."идентификатор_места" =
                       m."идентификатор"

                WHERE e."в_фонде" = TRUE

                GROUP BY m."идентификатор", m."название"
                ORDER BY amount DESC
                LIMIT 10;
            """)

            locations = cursor.fetchall()

    return {
        "statistics": statistics,
        "conditions": conditions,
        "locations": locations
    }