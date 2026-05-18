from __future__ import annotations

import os
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Iterator

import pymysql

from app.config import load_env


@dataclass
class DbConfig:
    host: str
    port: int
    user: str
    password: str
    database: str


def get_db_config() -> DbConfig | None:
    load_env()
    host = (os.getenv("DB_HOST") or "").strip()
    user = (os.getenv("DB_USER") or "").strip()
    password = (os.getenv("DB_PASSWORD") or "").strip()
    database = (os.getenv("DB_NAME") or "logs_seguridad").strip()
    port_raw = (os.getenv("DB_PORT") or "3306").strip()
    if not host or not user or not password:
        return None
    try:
        port = int(port_raw)
    except ValueError:
        port = 3306
    return DbConfig(host=host, port=port, user=user, password=password, database=database)


@contextmanager
def db_connection(cfg: DbConfig) -> Iterator[pymysql.connections.Connection]:
    conn = pymysql.connect(
        host=cfg.host,
        port=cfg.port,
        user=cfg.user,
        password=cfg.password,
        database=cfg.database,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False,
    )
    try:
        yield conn
    finally:
        conn.close()
