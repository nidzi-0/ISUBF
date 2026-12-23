
import os

import pytest

from database.connection import get_connection


EXPECTED_TABLES = {
    "авторы",
    "авторы_книг",
    "жанры",
    "жанры_книг",
    "журнал_действий",
    "издательства",
    "книги",
    "места_хранения",
    "перемещения",
    "поступления",
    "проверки_фонда",
    "роли",
    "состояния",
    "списание",
    "учетные_записи",
    "экземпляры"
}


@pytest.fixture(scope="module")
def db_cursor():

    if os.getenv("ISUBF_RUN_DB_TESTS") != "1":

        pytest.skip(
            "Проверки PostgreSQL не включены."
        )

    with get_connection() as connection:

        with connection.cursor() as cursor:

            cursor.execute(
                "SET TRANSACTION READ ONLY;"
            )

            yield cursor


def test_database_connection(db_cursor):

    db_cursor.execute("""
        SELECT
            current_database() AS database,
            current_user AS username;
    """)

    result = db_cursor.fetchone()

    assert result["database"] == "isubf"
    assert result["username"] == "isubf_app"


def test_database_tables(db_cursor):

    db_cursor.execute("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public'
          AND table_type = 'BASE TABLE';
    """)

    tables = {
        row["table_name"]
        for row in db_cursor.fetchall()
    }

    assert tables == EXPECTED_TABLES


def test_primary_keys(db_cursor):

    db_cursor.execute("""
        SELECT COUNT(*) AS amount
        FROM pg_constraint c
        JOIN pg_class t
            ON t.oid = c.conrelid
        JOIN pg_namespace n
            ON n.oid = t.relnamespace
        WHERE n.nspname = 'public'
          AND c.contype = 'p';
    """)

    assert db_cursor.fetchone()["amount"] == 16

def test_system_roles(db_cursor):

    db_cursor.execute("""
        SELECT "название" AS name
        FROM public."роли";
    """)

    roles = {
        row["name"]
        for row in db_cursor.fetchall()
    }

    assert roles == {
        "Администратор безопасности",
        "Администратор БД",
        "Оператор БД"
    }


def test_service_account_privileges(db_cursor):

    db_cursor.execute("""
        SELECT
            rolsuper,
            rolcreatedb,
            rolcreaterole,
            rolreplication,
            rolbypassrls

        FROM pg_roles

        WHERE rolname = current_user;
    """)

    privileges = db_cursor.fetchone()

    assert privileges is not None

    assert not any(privileges.values())


@pytest.mark.parametrize(
    "table,privilege,expected",
    [
        ("журнал_действий", "SELECT", True),
        ("журнал_действий", "INSERT", True),
        ("журнал_действий", "UPDATE", False),
        ("журнал_действий", "DELETE", False),
        ("журнал_действий", "TRUNCATE", False),

        ("экземпляры", "SELECT", True),
        ("экземпляры", "DELETE", False),
        ("экземпляры", "TRUNCATE", False),

        ("списание", "DELETE", False),
        ("перемещения", "UPDATE", False),
        ("проверки_фонда", "DELETE", False)
    ]
)
def test_table_privileges(
    db_cursor, table, privilege, expected
):

    db_cursor.execute("""
        SELECT has_table_privilege(
            current_user,
            %s,
            %s
        ) AS allowed;
    """, (
        f'public."{table}"',
        privilege
    ))

    assert (
        db_cursor.fetchone()["allowed"]
        == expected
    )


def test_inventory_numbers(db_cursor):

    db_cursor.execute("""
        SELECT "инвентарный_номер"

        FROM public."экземпляры"

        GROUP BY "инвентарный_номер"

        HAVING COUNT(*) > 1;
    """)

    assert db_cursor.fetchall() == []


def test_withdrawn_locations(db_cursor):

    db_cursor.execute("""
        SELECT COUNT(*) AS amount

        FROM public."экземпляры"

        WHERE "в_фонде" = FALSE

          AND "идентификатор_места"
              IS NOT NULL;
    """)

    assert db_cursor.fetchone()["amount"] == 0


def test_withdrawal_documents(db_cursor):

    db_cursor.execute("""
        SELECT COUNT(*) AS amount

        FROM public."экземпляры" e

        WHERE e."в_фонде" = FALSE

          AND NOT EXISTS (

              SELECT 1

              FROM public."списание" s

              WHERE s."идентификатор_экземпляра" =
                    e."идентификатор"
          );
    """)

    assert db_cursor.fetchone()["amount"] == 0


def test_withdrawn_not_active(db_cursor):

    db_cursor.execute("""
        SELECT COUNT(*) AS amount

        FROM public."списание" s

        JOIN public."экземпляры" e

          ON e."идентификатор" =
             s."идентификатор_экземпляра"

        WHERE e."в_фонде" = TRUE;
    """)

    assert db_cursor.fetchone()["amount"] == 0


def test_different_movement_locations(db_cursor):

    db_cursor.execute("""
        SELECT COUNT(*) AS amount

        FROM public."перемещения"

        WHERE "исходное_место" = "новое_место";
    """)

    assert db_cursor.fetchone()["amount"] == 0


def test_missing_copy_checks(db_cursor):

    db_cursor.execute("""
        SELECT COUNT(*) AS amount

        FROM public."проверки_фонда"

        WHERE "найден" = FALSE

          AND (
              "фактическое_место" IS NOT NULL

              OR "фактическое_состояние"
                 IS NOT NULL
          );
    """)

    assert db_cursor.fetchone()["amount"] == 0


def test_found_copy_checks(db_cursor):

    db_cursor.execute("""
        SELECT COUNT(*) AS amount

        FROM public."проверки_фонда"

        WHERE "найден" = TRUE

          AND (
              "фактическое_место" IS NULL

              OR "фактическое_состояние"
                 IS NULL
          );
    """)

    assert db_cursor.fetchone()["amount"] == 0


def test_nonnegative_prices(db_cursor):

    db_cursor.execute("""
        SELECT COUNT(*) AS amount

        FROM public."экземпляры"

        WHERE "стоимость_поступления" < 0;
    """)

    assert db_cursor.fetchone()["amount"] == 0


def test_withdrawal_dates(db_cursor):

    db_cursor.execute("""
        SELECT COUNT(*) AS amount

        FROM public."списание" s

        JOIN public."экземпляры" e

          ON e."идентификатор" =
             s."идентификатор_экземпляра"

        JOIN public."поступления" p

          ON p."идентификатор" =
             e."идентификатор_поступления"

        WHERE s."дата_списания" <
              p."дата_поступления";
    """)

    assert db_cursor.fetchone()["amount"] == 0


def test_fund_statistics(db_cursor):

    db_cursor.execute("""
        SELECT

            COUNT(*) AS total,

            COUNT(*) FILTER (
                WHERE "в_фонде" = TRUE
            ) AS active,

            COUNT(*) FILTER (
                WHERE "в_фонде" = FALSE
            ) AS withdrawn

        FROM public."экземпляры";
    """)

    result = db_cursor.fetchone()

    assert result["total"] == (
        result["active"] + result["withdrawn"]
    )
