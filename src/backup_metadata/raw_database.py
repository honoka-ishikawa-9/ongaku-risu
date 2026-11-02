import time
import atexit

import psycopg
from psycopg.rows import tuple_row

from src.core.logger import logger
from src.external import init_pgdata, pg_ctl_start


class RawDatabase:

    _CREATE_RAW_TABLE_SQL = """
    CREATE TABLE IF NOT EXISTS raw (
        id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        source_id TEXT UNIQUE NOT NULL,
        content TEXT NOT NULL DEFAULT '',
        ts INTEGER NOT NULL
    );
    """

    def __init__(self, pgdata: str, port: int, dbname: str, auto_create: bool = True) -> None:
        init_pgdata(pgdata, port=port)
        pg_ctl_start(pgdata)

        # create database
        _conn = psycopg.connect(user="postgres", dbname="postgres", port=port)
        _conn.autocommit = True
        _cur = _conn.cursor(row_factory=tuple_row)

        _cur.execute("SELECT datname FROM pg_database;")
        names = set(r[0] for r in _cur.fetchall())
        logger.info(f"List databases. {pgdata, port} {names}")

        if dbname not in names:
            if not auto_create:
                raise RuntimeError(f"Database not exist. {dbname}")

            _cur.execute(f'CREATE DATABASE "{dbname}";')

        _conn.close()

        self.conn = psycopg.connect(user="postgres", dbname=dbname, port=port)
        self.conn.autocommit = True
        self.cur = self.conn.cursor(row_factory=tuple_row)

        self.cur.execute(self._CREATE_RAW_TABLE_SQL)

        atexit.register(self.close)

    def close(self) -> None:
        self.cur.close()
        self.conn.close()

    def insert_contents(self, source_ids: list[str], contents: list[str]) -> None:
        """
        Insert data.  
        Will update if source_id exist.
        """
        if len(source_ids) != len(contents):
            raise ValueError(f"source_ids and contents length mismatch. {len(source_ids)} {len(contents)}")

        sql = ('INSERT INTO raw (source_id, content, ts) VALUES (%s, %s, %s) '
               'ON CONFLICT (source_id) DO UPDATE SET content = EXCLUDED.content, ts = EXCLUDED.ts;')
        try:
            values = list(zip(source_ids, contents, [int(time.time())] * len(source_ids)))
            self.cur.executemany(sql, values)
            self.conn.commit()
            logger.info(f"Inserted {len(contents)} contents.")
        except Exception:
            self.conn.rollback()
            raise

    def select_source_ids(self) -> list[str]:
        sql_query = "SELECT source_id FROM raw;"
        self.cur.execute(sql_query)
        rows = self.cur.fetchall()
        source_ids = [r[0] for r in rows]
        logger.info(f"Got {len(source_ids)} source ids.")
        return source_ids

    def select_contents_by_source_ids(self, source_ids: list[str]) -> list[str]:
        if not source_ids:
            return []

        sql_query = "SELECT source_id, content FROM raw WHERE source_id = ANY(%s);"
        self.cur.execute(sql_query, [list(source_ids)])
        rows_dict = {r[0]: r[1] for r in self.cur.fetchall()}
        contents = [rows_dict.get(sid, "") for sid in source_ids]
        logger.info(f"Got {len(contents)} contents.")
        return contents

