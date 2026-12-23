
from unittest.mock import Mock

import pytest

from security.permissions import (
    SECURITY_ADMIN,
    DB_ADMIN,
    OPERATOR,
    get_access_level,
    has_access,
    roles_for,
    require_access
)


ROLES = [
    SECURITY_ADMIN,
    DB_ADMIN,
    OPERATOR
]


# Ожидаемая матрица доступа

EXPECTED_MATRIX = [
    ("Главная", "R", "R", "R"),
    ("Каталог книг", "R", "F", "W"),
    ("Экземпляры", "R", "F", "W"),
    ("Поступления", "R", "F", "E"),
    ("Перемещения", "R", "F", "E"),
    ("Проверки фонда", "R", "F", "E"),
    ("Списание", "R", "F", "E"),
    ("Справочники", "R", "F", "W"),
    ("Отчёты", "R", "F", "R"),
    ("Пользователи", "F", "R", "N"),
    ("Журнал действий", "R", "R", "N"),
    ("Резервные копии", "N", "F", "N")
]


@pytest.mark.parametrize(
    "section,security,db,operator",
    EXPECTED_MATRIX
)
def test_access_matrix(
    section, security, db, operator
):

    expected = [security, db, operator]

    for role, access in zip(ROLES, expected):

        assert get_access_level(
            role, section
        ) == access


@pytest.mark.parametrize(
    "role,section,action,expected",
    [
        (SECURITY_ADMIN, "Пользователи", "manage", True),
        (SECURITY_ADMIN, "Каталог книг", "edit", False),
        (SECURITY_ADMIN, "Резервные копии", "view", False),

        (DB_ADMIN, "Справочники", "delete", True),
        (DB_ADMIN, "Пользователи", "manage", False),
        (DB_ADMIN, "Резервные копии", "backup", True),

        (OPERATOR, "Каталог книг", "add", True),
        (OPERATOR, "Каталог книг", "edit", True),
        (OPERATOR, "Каталог книг", "delete", False),

        (OPERATOR, "Поступления", "execute", True),
        (OPERATOR, "Перемещения", "execute", True),
        (OPERATOR, "Проверки фонда", "execute", True),
        (OPERATOR, "Списание", "execute", True),

        (OPERATOR, "Пользователи", "view", False),
        (OPERATOR, "Журнал действий", "view", False),
        (OPERATOR, "Резервные копии", "backup", False)
    ]
)
def test_permissions(
    role, section, action, expected
):

    assert has_access(
        role, section, action
    ) == expected


def test_unknown_role():

    assert not has_access(
        "Неизвестная роль",
        "Главная"
    )


def test_unknown_section():

    assert not has_access(
        DB_ADMIN,
        "Несуществующий раздел"
    )


def test_unknown_action():

    assert not has_access(
        DB_ADMIN,
        "Каталог книг",
        "unknown_action"
    )


def test_reference_delete_roles():

    assert roles_for(
        "Справочники",
        "delete"
    ) == {DB_ADMIN}


def test_user_management_roles():

    assert roles_for(
        "Пользователи",
        "manage"
    ) == {SECURITY_ADMIN}


def test_backup_roles():

    assert roles_for(
        "Резервные копии",
        "backup"
    ) == {DB_ADMIN}


def test_allowed_operation():

    cursor = Mock()

    cursor.fetchone.return_value = {
        "role": OPERATOR
    }

    user = {
        "идентификатор": 3,
        "роль": OPERATOR
    }

    result = require_access(
        cursor,
        user,
        "Перемещения",
        "execute"
    )

    assert result == OPERATOR


def test_forbidden_operation():

    cursor = Mock()

    cursor.fetchone.return_value = {
        "role": OPERATOR
    }

    user = {
        "идентификатор": 3,
        "роль": OPERATOR
    }

    with pytest.raises(PermissionError):

        require_access(
            cursor,
            user,
            "Пользователи",
            "manage"
        )


def test_blocked_user():

    cursor = Mock()

    cursor.fetchone.return_value = None

    user = {
        "идентификатор": 3,
        "роль": OPERATOR
    }

    with pytest.raises(PermissionError):

        require_access(
            cursor,
            user,
            "Каталог книг",
            "edit"
        )


def test_changed_role():

    cursor = Mock()

    cursor.fetchone.return_value = {
        "role": SECURITY_ADMIN
    }

    user = {
        "идентификатор": 3,
        "роль": OPERATOR
    }

    with pytest.raises(PermissionError):

        require_access(
            cursor,
            user,
            "Каталог книг",
            "view"
        )
