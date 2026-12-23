
import os
import subprocess
import tempfile

from datetime import datetime
from pathlib import Path
from uuid import uuid4

from database.connection import get_connection
from security.permissions import require_access


BACKUP_DIR = (
    Path(os.getenv("LOCALAPPDATA") or Path.home())
    / "ISUBF"
    / "backups"
)

PG_BIN = Path(
    r"C:\Program Files\PostgreSQL\16\bin"
)


def get_tool(name):

    path = PG_BIN / name

    if not path.is_file():

        raise RuntimeError(
            f"Утилита PostgreSQL не найдена:\n{path}"
        )

    return path


def run_command(command, env=None):

    try:

        result = subprocess.run(
            [str(value) for value in command],
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=60,
            shell=False,
            creationflags=getattr(
                subprocess,
                "CREATE_NO_WINDOW",
                0
            )
        )

    except subprocess.TimeoutExpired:

        raise RuntimeError(
            "Превышено время выполнения операции."
        )

    if result.returncode != 0:

        raise RuntimeError(
            result.stderr.strip()
            or "Ошибка выполнения утилиты PostgreSQL."
        )

    return result.stdout


def check_permission(user, action="view"):

    with get_connection() as connection:
        with connection.cursor() as cursor:

            require_access(
                cursor,
                user,
                "Резервные копии",
                action
            )


def get_backup_directory(user):

    check_permission(user)

    BACKUP_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    return BACKUP_DIR


def get_backups(user):

    directory = get_backup_directory(user)

    records = []

    for path in directory.glob("isubf_*.backup"):

        if path.is_symlink() or not path.is_file():
            continue

        stat = path.stat()

        records.append({
            "name": path.name,
            "size": stat.st_size,
            "date": datetime.fromtimestamp(
                stat.st_mtime
            )
        })

    records.sort(
        key=lambda record: record["date"],
        reverse=True
    )

    return records


def escape_pgpass(value):

    return (
        str(value)
        .replace("\\", "\\\\")
        .replace(":", "\\:")
    )


def check_archive(path):

    if not path.is_file():
        raise ValueError("Файл копии не найден.")

    if path.stat().st_size == 0:
        raise ValueError("Файл резервной копии пуст.")

    pg_restore = get_tool("pg_restore.exe")

    # Проверка структуры архива

    contents = run_command([
        pg_restore,
        "--list",
        path
    ])

    if not contents.strip():

        raise RuntimeError(
            "Не удалось прочитать содержимое архива."
        )

    # Чтение архива и формирование SQL без
    # выполнения запросов в рабочей базе

    run_command([
        pg_restore,
        "--exit-on-error",
        "--file",
        os.devnull,
        path
    ])


def verify_backup(filename, user):

    check_permission(user, "backup")

    if (
        Path(filename).name != filename
        or not filename.startswith("isubf_")
        or not filename.endswith(".backup")
    ):

        raise ValueError(
            "Некорректное имя резервной копии."
        )

    path = BACKUP_DIR / filename

    if path.is_symlink():

        raise ValueError(
            "Недопустимый файл резервной копии."
        )

    check_archive(path)

    return True


def create_backup(user):

    pg_dump = get_tool("pg_dump.exe")

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    suffix = uuid4().hex[:8]

    filename = (
        f"isubf_{timestamp}_{suffix}.backup"
    )

    final_path = BACKUP_DIR / filename

    temporary_path = BACKUP_DIR / (
        filename + ".part"
    )

    published = False

    try:

        with get_connection() as connection:
            with connection.cursor() as cursor:

                # Проверка действующей роли пользователя

                require_access(
                    cursor,
                    user,
                    "Резервные копии",
                    "backup"
                )

                # Получение параметров текущего подключения

                info = connection.info

                host = info.host
                port = str(info.port)
                database = info.dbname
                username = info.user
                password = info.password

                if database != "isubf":

                    raise RuntimeError(
                        "Необходимо подключиться к базе isubf."
                    )

                if username != "isubf_app":

                    raise RuntimeError(
                        "Используйте служебную роль isubf_app."
                    )

                BACKUP_DIR.mkdir(
                    parents=True,
                    exist_ok=True
                )

                # Временный файл авторизации PostgreSQL

                with tempfile.TemporaryDirectory(
                    prefix="isubf_pgpass_"
                ) as temp_dir:

                    password_file = (
                        Path(temp_dir) / "pgpass.conf"
                    )

                    password_line = ":".join(
                        escape_pgpass(value)
                        for value in [
                            host,
                            port,
                            database,
                            username,
                            password or ""
                        ]
                    )

                    password_file.write_text(
                        password_line + "\n",
                        encoding="utf-8"
                    )

                    password_file.chmod(0o600)

                    env = os.environ.copy()

                    env.pop("PGPASSWORD", None)
                    env.pop("PGSERVICE", None)
                    env.pop("PGHOSTADDR", None)
                    env.pop("PGOPTIONS", None)
                    env.pop("DB_PASSWORD", None)

                    env["PGPASSFILE"] = str(
                        password_file
                    )

                    env["PGCONNECT_TIMEOUT"] = "10"

                    # Создание полной логической копии

                    run_command([
                        pg_dump,

                        "--host", host,
                        "--port", port,
                        "--username", username,
                        "--dbname", database,

                        "--format", "custom",
                        "--no-password",
                        "--lock-wait-timeout=5s",

                        "--file", temporary_path

                    ], env=env)

                # Проверка созданного архива

                check_archive(temporary_path)

                # Переименование только после проверки

                temporary_path.replace(final_path)

                published = True

                size = final_path.stat().st_size

                # Регистрация действия в журнале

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
                    "Создание резервной копии",
                    "резервные_копии",
                    None,

                    f"Файл: {filename}. "
                    f"Размер: {size} байт. "
                    "Архив успешно прочитан."
                ))

        return final_path

    except Exception:

        if published:
            final_path.unlink(missing_ok=True)

        raise

    finally:

        temporary_path.unlink(
            missing_ok=True
        )
