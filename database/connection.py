import psycopg
from psycopg.rows import dict_row

from config import DB_CONFIG


def get_connection():
    """Создание подключения к PostgreSQL."""

    return psycopg.connect(
        **DB_CONFIG,
        row_factory=dict_row
    )