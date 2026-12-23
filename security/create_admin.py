from getpass import getpass

from database.connection import get_connection
from security.passwords import hash_password


def main():
    login = "admin_security"

    password = getpass("Введите пароль администратора: ")
    confirmation = getpass("Повторите пароль: ")

    if password != confirmation:
        print("Пароли не совпадают.")
        return

    if len(password) < 12:
        print("Пароль должен содержать минимум 12 символов.")
        return

    password_hash = hash_password(password)

    with get_connection() as connection:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT "идентификатор"
                FROM public."роли"
                WHERE "название" = %s
            """, ("Администратор безопасности",))

            role = cursor.fetchone()

            if role is None:
                print("Не найдена необходимая роль.")
                return

            cursor.execute("""
                INSERT INTO public."учетные_записи" (
                    "логин",
                    "хэш_пароля",
                    "идентификатор_роли",
                    "активна"
                )
                VALUES (%s, %s, %s, TRUE)
                ON CONFLICT ("логин") DO NOTHING
                RETURNING "идентификатор"
            """, (
                login,
                password_hash,
                role["идентификатор"]
            ))

            if cursor.fetchone() is None:
                print("Такая учётная запись уже существует.")
                return

    print("Администратор успешно создан.")
    print(f"Логин: {login}")
    print("Роль: Администратор безопасности")


if __name__ == "__main__":
    main()