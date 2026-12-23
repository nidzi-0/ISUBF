from getpass import getpass

from database.connection import get_connection
from security.passwords import hash_password


def main():

    login = input("Введите логин пользователя: ").strip()

    password = getpass("Введите новый пароль: ")
    confirmation = getpass("Повторите новый пароль: ")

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
                UPDATE public."учетные_записи"
                SET "хэш_пароля" = %s
                WHERE "логин" = %s
                RETURNING "логин";
            """, (password_hash, login))

            if cursor.fetchone() is None:
                print("Пользователь не найден.")
                return

    print("Пароль успешно изменён.")
    print(f"Пользователь: {login}")


if __name__ == "__main__":
    main()