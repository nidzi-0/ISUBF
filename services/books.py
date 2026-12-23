from database.connection import get_connection


EDIT_ROLES = {
    "Администратор БД",
    "Оператор БД"
}


def get_books(search=""):
    """Получение каталога с поиском."""

    with get_connection() as connection:
        with connection.cursor() as cursor:

            cursor.execute("""
                WITH catalog AS (
                    SELECT
                        b."идентификатор" AS id,
                        b."название" AS title,
                        b.isbn,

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

                        COALESCE((
                            SELECT STRING_AGG(
                                g."название",
                                ', ' ORDER BY g."название"
                            )
                            FROM public."жанры_книг" bg
                            JOIN public."жанры" g
                              ON g."идентификатор" =
                                 bg."идентификатор_жанра"
                            WHERE bg."идентификатор_книги" =
                                  b."идентификатор"
                        ), '') AS genres,

                        p."название" AS publisher,
                        b."год_издания" AS year,

                        (
                            SELECT COUNT(*)
                            FROM public."экземпляры" e
                            WHERE e."идентификатор_книги" =
                                  b."идентификатор"
                        ) AS total_copies,

                        (
                            SELECT COUNT(*)
                            FROM public."экземпляры" e
                            WHERE e."идентификатор_книги" =
                                  b."идентификатор"
                              AND e."в_фонде" = TRUE
                        ) AS active_copies

                    FROM public."книги" b

                    LEFT JOIN public."издательства" p
                      ON p."идентификатор" =
                         b."идентификатор_издательства"
                )

                SELECT *
                FROM catalog
                WHERE CONCAT_WS(
                    ' ',
                    title,
                    isbn,
                    authors,
                    genres,
                    publisher,
                    year
                ) ILIKE %s

                ORDER BY title;
            """, (f"%{search.strip()}%",))

            return cursor.fetchall()


def get_book(book_id):
    """Получение полной информации об издании."""

    with get_connection() as connection:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT
                    b.*,

                    ARRAY(
                        SELECT "идентификатор_автора"
                        FROM public."авторы_книг"
                        WHERE "идентификатор_книги" =
                              b."идентификатор"
                    ) AS author_ids,

                    ARRAY(
                        SELECT "идентификатор_жанра"
                        FROM public."жанры_книг"
                        WHERE "идентификатор_книги" =
                              b."идентификатор"
                    ) AS genre_ids

                FROM public."книги" b
                WHERE b."идентификатор" = %s;
            """, (book_id,))

            return cursor.fetchone()


def get_references():
    """Получение справочников для формы книги."""

    with get_connection() as connection:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT
                    "идентификатор" AS id,
                    CONCAT_WS(
                        ' ',
                        "фамилия",
                        "имя",
                        "отчество"
                    ) AS name
                FROM public."авторы"
                ORDER BY name;
            """)

            authors = cursor.fetchall()

            cursor.execute("""
                SELECT
                    "идентификатор" AS id,
                    "название" AS name
                FROM public."жанры"
                ORDER BY name;
            """)

            genres = cursor.fetchall()

            cursor.execute("""
                SELECT
                    "идентификатор" AS id,
                    "название" AS name
                FROM public."издательства"
                ORDER BY name;
            """)

            publishers = cursor.fetchall()

    return {
        "authors": authors,
        "genres": genres,
        "publishers": publishers
    }


def save_book(data, user, book_id=None):
    """Добавление или изменение книжного издания."""

    if not data["title"].strip():
        raise ValueError("Укажите название книги.")

    values = (
        data["title"].strip(),
        data["isbn"] or None,
        data["publisher_id"],
        data["year"],
        data["description"] or None
    )

    with get_connection() as connection:
        with connection.cursor() as cursor:

            # Проверка действующей роли пользователя

            cursor.execute("""
                SELECT r."название" AS role
                FROM public."учетные_записи" u
                JOIN public."роли" r
                  ON r."идентификатор" =
                     u."идентификатор_роли"
                WHERE u."идентификатор" = %s
                  AND u."активна" = TRUE;
            """, (user["идентификатор"],))

            account = cursor.fetchone()

            if not account or account["role"] not in EDIT_ROLES:
                raise PermissionError(
                    "Недостаточно прав для изменения каталога."
                )

            if book_id is None:

                cursor.execute("""
                    INSERT INTO public."книги" (
                        "название",
                        isbn,
                        "идентификатор_издательства",
                        "год_издания",
                        "описание"
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING "идентификатор";
                """, values)

                book_id = cursor.fetchone()["идентификатор"]
                operation = "Добавление книги"

            else:

                cursor.execute("""
                    UPDATE public."книги"
                    SET
                        "название" = %s,
                        isbn = %s,
                        "идентификатор_издательства" = %s,
                        "год_издания" = %s,
                        "описание" = %s
                    WHERE "идентификатор" = %s;
                """, (*values, book_id))

                if cursor.rowcount == 0:
                    raise ValueError("Книга не найдена.")

                operation = "Редактирование книги"

            # Обновляем связи с авторами

            cursor.execute("""
                DELETE FROM public."авторы_книг"
                WHERE "идентификатор_книги" = %s;
            """, (book_id,))

            for author_id in data["author_ids"]:

                cursor.execute("""
                    INSERT INTO public."авторы_книг" (
                        "идентификатор_книги",
                        "идентификатор_автора"
                    )
                    VALUES (%s, %s);
                """, (book_id, author_id))

            # Обновляем связи с жанрами

            cursor.execute("""
                DELETE FROM public."жанры_книг"
                WHERE "идентификатор_книги" = %s;
            """, (book_id,))

            for genre_id in data["genre_ids"]:

                cursor.execute("""
                    INSERT INTO public."жанры_книг" (
                        "идентификатор_книги",
                        "идентификатор_жанра"
                    )
                    VALUES (%s, %s);
                """, (book_id, genre_id))

            # Записываем действие в журнал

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
                "книги",
                book_id,
                data["title"]
            ))

    return book_id