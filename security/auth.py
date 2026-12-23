from database.connection import get_connection
from security.passwords import verify_password


def authenticate(login: str, password: str):
    """Авторизация пользователя системы."""

    login = login.strip()

    if not login or not password:
        return None

    with get_connection() as connection:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT
                    u."идентификатор",
                    u."логин",
                    u."хэш_пароля",
                    u."активна",
                    r."название" AS "роль"
                FROM public."учетные_записи" AS u
                JOIN public."роли" AS r
                    ON u."идентификатор_роли" =
                       r."идентификатор"
                WHERE u."логин" = %s
            """, (login,))

            user = cursor.fetchone()

    if user is None:
        return None

    if not user["активна"]:
        return None

    if not verify_password(
        password,
        user["хэш_пароля"]
    ):
        return None

    return {
        "идентификатор": user["идентификатор"],
        "логин": user["логин"],
        "роль": user["роль"]
    }