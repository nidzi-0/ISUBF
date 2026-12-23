from getpass import getpass

from database.connection import get_connection
from security.passwords import hash_password


ACCOUNTS = [
    ("admin_db", "Администратор БД"),
    ("operator", "Оператор БД")
]


def create_account(login, role_name):

    print("\n" + "=" * 50)
    print(f"Создание пользователя: {login}")
    print(f"Роль: {role_name}")
    print("=" * 50)

    with get_connection() as connection:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT "идентификатор"
                FROM public."учетные_записи"
                WHERE "логин" = %s;
            """, (login,))

            if cursor.fetchone():
                print("Учётная запись уже существует.")
                return

            cursor.execute("""
                SELECT "идентификатор"
                FROM public."роли"
                WHERE "название" = %s;
            """, (role_name,))

            role = cursor.fetchone()

            if role is None:
                print("Необходимая роль не найдена.")
                return

            role_id = role["идентификатор"]

    while True:

        password = getpass("Введите пароль: ")
        confirmation = getpass("Повторите пароль: ")

        if password != confirmation:
            print("Пароли не совпадают.")
            continue

        if len(password) < 12:
            print("Пароль должен содержать минимум 12 символов.")
            continue

        break

    password_hash = hash_password(password)

    with get_connection() as connection:
        with connection.cursor() as cursor:

            cursor.execute("""
                INSERT INTO public."учетные_записи" (
                    "логин",
                    "хэш_пароля",
                    "идентификатор_роли",
                    "активна"
                )
                VALUES (%s, %s, %s, TRUE)
                ON CONFLICT ("логин") DO NOTHING
                RETURNING "идентификатор";
            """, (
                login,
                password_hash,
                role_id
            ))

            if cursor.fetchone() is None:
                print("Учётная запись уже существует.")
                return

    print("Учётная запись успешно создана.")


def main():

    for login, role_name in ACCOUNTS:
        create_account(login, role_name)

    print("\nСоздание пользователей завершено.")


if __name__ == "__main__":
    main()