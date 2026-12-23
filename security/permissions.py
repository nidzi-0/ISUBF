
from database.connection import get_connection


SECURITY_ADMIN = "Администратор безопасности"
DB_ADMIN = "Администратор БД"
OPERATOR = "Оператор БД"


ACCESS_MATRIX = {
    "Главная": ("R", "R", "R"),
    "Каталог книг": ("R", "F", "W"),
    "Экземпляры": ("R", "F", "W"),
    "Поступления": ("R", "F", "E"),
    "Перемещения": ("R", "F", "E"),
    "Проверки фонда": ("R", "F", "E"),
    "Списание": ("R", "F", "E"),
    "Справочники": ("R", "F", "W"),
    "Отчёты": ("R", "F", "R"),
    "Пользователи": ("F", "R", "N"),
    "Журнал действий": ("R", "R", "N"),
    "Резервные копии": ("N", "F", "N")
}


ROLE_INDEX = {
    SECURITY_ADMIN: 0,
    DB_ADMIN: 1,
    OPERATOR: 2
}


PERMISSIONS = {
    "N": set(),
    "R": {"view"},
    "E": {"view", "execute"},
    "W": {"view", "add", "edit"},
    "F": {
        "view",
        "add",
        "edit",
        "delete",
        "execute",
        "manage",
        "backup"
    }
}


def get_access_level(role, section):

    if role not in ROLE_INDEX:
        return "N"

    if section not in ACCESS_MATRIX:
        return "N"

    index = ROLE_INDEX[role]

    return ACCESS_MATRIX[section][index]


def has_access(role, section, action="view"):

    level = get_access_level(role, section)

    return action in PERMISSIONS[level]


def roles_for(section, action="view"):

    return {
        role for role in ROLE_INDEX
        if has_access(role, section, action)
    }


def require_roles(cursor, user, allowed_roles):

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

    if not account:

        raise PermissionError(
            "Учётная запись неактивна."
        )

    if account["role"] != user["роль"]:

        raise PermissionError(
            "Ваша роль изменилась. "
            "Необходимо повторно авторизоваться."
        )

    if account["role"] not in allowed_roles:

        raise PermissionError(
            "Недостаточно прав для выполнения операции."
        )

    return account["role"]


def require_access(cursor, user, section, action):

    return require_roles(
        cursor,
        user,
        roles_for(section, action)
    )


def get_session_status(user):

    with get_connection() as connection:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT
                    u."активна" AS active,
                    r."название" AS role

                FROM public."учетные_записи" u

                JOIN public."роли" r
                  ON r."идентификатор" =
                     u."идентификатор_роли"

                WHERE u."идентификатор" = %s;
            """, (user["идентификатор"],))

            account = cursor.fetchone()

    if account is None:
        return False, "Учётная запись не найдена."

    if not account["active"]:
        return False, "Ваша учётная запись заблокирована."

    if account["role"] != user["роль"]:
        return False, "Ваша роль была изменена."

    if account["role"] not in ROLE_INDEX:
        return False, "Неизвестная роль пользователя."

    return True, ""
