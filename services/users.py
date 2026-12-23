
import re

from database.connection import get_connection
from security.passwords import hash_password


SECURITY_ROLE = "Администратор безопасности"
DB_ADMIN_ROLE = "Администратор БД"

READ_ROLES = {
    SECURITY_ROLE,
    DB_ADMIN_ROLE
}

MANAGE_ROLES = {
    SECURITY_ROLE
}

SYSTEM_ROLES = {
    SECURITY_ROLE,
    DB_ADMIN_ROLE,
    "Оператор БД"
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

    return account["role"]


def get_roles(user):

    with get_connection() as connection:
        with connection.cursor() as cursor:

            check_permission(
                cursor, user, READ_ROLES
            )

            cursor.execute("""
                SELECT
                    "идентификатор" AS id,
                    "название" AS name

                FROM public."роли"

                ORDER BY "идентификатор";
            """)

            return [
                role for role in cursor.fetchall()
                if role["name"] in SYSTEM_ROLES
            ]


def get_users(user):

    with get_connection() as connection:
        with connection.cursor() as cursor:

            check_permission(
                cursor, user, READ_ROLES
            )

            cursor.execute("""
                SELECT
                    u."идентификатор" AS id,
                    u."логин" AS login,
                    r."название" AS role,
                    u."идентификатор_роли" AS role_id,
                    u."активна" AS active,
                    u."дата_создания" AS created_at

                FROM public."учетные_записи" u

                JOIN public."роли" r
                  ON r."идентификатор" =
                     u."идентификатор_роли"

                ORDER BY u."логин";
            """)

            return cursor.fetchall()


def validate_password(password):

    if len(password) < 12:

        raise ValueError(
            "Пароль должен содержать минимум 12 символов."
        )

    if len(password) > 256:

        raise ValueError(
            "Пароль не должен превышать 256 символов."
        )

    if not password.strip():

        raise ValueError(
            "Пароль не может состоять только из пробелов."
        )


def get_role(cursor, role_id):

    cursor.execute("""
        SELECT "название" AS name

        FROM public."роли"

        WHERE "идентификатор" = %s;
    """, (role_id,))

    role = cursor.fetchone()

    if not role or role["name"] not in SYSTEM_ROLES:

        raise ValueError("Недопустимая роль пользователя.")

    return role["name"]


def get_target(cursor, target_id):

    cursor.execute("""
        SELECT
            u."идентификатор" AS id,
            u."логин" AS login,
            u."активна" AS active,
            r."название" AS role

        FROM public."учетные_записи" u

        JOIN public."роли" r
          ON r."идентификатор" =
             u."идентификатор_роли"

        WHERE u."идентификатор" = %s

        FOR UPDATE OF u;
    """, (target_id,))

    account = cursor.fetchone()

    if account is None:
        raise ValueError("Пользователь не найден.")

    return account


def write_log(cursor, user, operation, target_id, details):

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
        "учетные_записи",
        target_id,
        details
    ))


def create_user(login, password, role_id, user):

    login = login.strip()

    if not re.fullmatch(r"[a-zA-Z0-9_.-]{3,100}", login):

        raise ValueError(
            "Логин должен содержать от 3 до 100 символов: "
            "латинские буквы, цифры, точку, дефис "
            "или подчёркивание."
        )

    validate_password(password)

    with get_connection() as connection:
        with connection.cursor() as cursor:

            check_permission(
                cursor, user, MANAGE_ROLES
            )

            role_name = get_role(cursor, role_id)

            password_hash = hash_password(password)

            cursor.execute("""
                INSERT INTO public."учетные_записи" (
                    "логин",
                    "хэш_пароля",
                    "идентификатор_роли",
                    "активна"
                )

                VALUES (%s, %s, %s, TRUE)

                RETURNING "идентификатор";

            """, (
                login,
                password_hash,
                role_id
            ))

            target_id = cursor.fetchone()["идентификатор"]

            write_log(
                cursor,
                user,
                "Создание пользователя",
                target_id,
                f"Логин: {login}. Роль: {role_name}."
            )

    return target_id


def change_role(target_id, role_id, user):

    if target_id == user["идентификатор"]:

        raise ValueError(
            "Нельзя изменять собственную роль."
        )

    with get_connection() as connection:
        with connection.cursor() as cursor:

            check_permission(
                cursor, user, MANAGE_ROLES
            )

            target = get_target(cursor, target_id)

            role_name = get_role(cursor, role_id)

            if target["role"] == role_name:
                return

            cursor.execute("""
                UPDATE public."учетные_записи"

                SET "идентификатор_роли" = %s

                WHERE "идентификатор" = %s;

            """, (role_id, target_id))

            write_log(
                cursor,
                user,
                "Изменение роли пользователя",
                target_id,
                f"Логин: {target['login']}. "
                f"Роль: {target['role']} -> {role_name}."
            )


def reset_user_password(target_id, password, user):

    validate_password(password)

    with get_connection() as connection:
        with connection.cursor() as cursor:

            check_permission(
                cursor, user, MANAGE_ROLES
            )

            target = get_target(cursor, target_id)

            password_hash = hash_password(password)

            cursor.execute("""
                UPDATE public."учетные_записи"

                SET "хэш_пароля" = %s

                WHERE "идентификатор" = %s;

            """, (password_hash, target_id))

            write_log(
                cursor,
                user,
                "Сброс пароля",
                target_id,
                f"Изменён пароль пользователя "
                f"{target['login']}."
            )


def set_user_active(target_id, active, user):

    if type(active) is not bool:
        raise ValueError("Некорректный статус.")

    if target_id == user["идентификатор"] and not active:

        raise ValueError(
            "Нельзя заблокировать собственную "
            "учётную запись."
        )

    with get_connection() as connection:
        with connection.cursor() as cursor:

            check_permission(
                cursor, user, MANAGE_ROLES
            )

            target = get_target(cursor, target_id)

            if target["active"] == active:
                return

            cursor.execute("""
                UPDATE public."учетные_записи"

                SET "активна" = %s

                WHERE "идентификатор" = %s;

            """, (active, target_id))

            operation = (
                "Разблокировка пользователя"
                if active
                else "Блокировка пользователя"
            )

            write_log(
                cursor,
                user,
                operation,
                target_id,
                f"Логин: {target['login']}."
            )
