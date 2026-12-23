import psycopg

from database.connection import get_connection


def main():
    try:
        with get_connection() as connection:
            with connection.cursor() as cursor:

                cursor.execute("""
                    SELECT
                        current_database() AS database,
                        current_user AS username,
                        version() AS version;
                """)

                info = cursor.fetchone()

                print("=" * 50)
                print("ПОДКЛЮЧЕНИЕ УСПЕШНО")
                print("=" * 50)

                print(f"База данных: {info['database']}")
                print(f"Пользователь: {info['username']}")
                print(f"Версия: {info['version']}")

                cursor.execute("""
                    SELECT table_name
                    FROM information_schema.tables
                    WHERE table_schema = 'public'
                      AND table_type = 'BASE TABLE'
                    ORDER BY table_name;
                """)

                tables = cursor.fetchall()

                print(f"\nКоличество таблиц: {len(tables)}")
                print("\nСписок таблиц:")

                for index, table in enumerate(tables, 1):
                    print(f"{index}. {table['table_name']}")

                print("=" * 50)

    except psycopg.Error as error:
        print("Ошибка подключения к PostgreSQL:")
        print(error)


if __name__ == "__main__":
    main()