import psycopg
from psycopg.rows import tuple_row

from src.core.logger import logger

_CREATE_DATABASE_SQL = "CREATE DATABASE {dbname};"


class RawDatabase:

    PORT = 55432

    # source_id UNIQUE
    _CREATE_RAW_TABLE_SQL = """
    CREATE TABLE raw (
        id SERIAL PRIMARY KEY,
        source_id VARCHAR(255) UNIQUE NOT NULL,
        content TEXT NOT NULL DEFAULT ''
    );
    """

    @classmethod
    def list_album_databases(cls) -> list[str]:
        """
        列举专辑数据库。
        """
        db = cls(dbname="postgres")
        db.conn.autocommit = True

        db.cur.execute("SELECT datname FROM pg_database;")
        names = set(r[0] for r in db.cur.fetchall())
        logger.info(f"List album databases. {names}")
        return names

    @classmethod
    def create_raw_database(cls, dbname: str, exist_ok: bool = True) -> None:
        """
        创建原始数据数据库。

        :param exist_ok: 已经存在数据库则直接返回
        """
        if dbname in cls.list_album_databases():
            msg = f"Raw database already exist. {dbname}"
            if exist_ok:
                logger.info(msg)
                return
            else:
                raise RuntimeError(msg)

        db = cls(dbname="postgres")
        db.conn.autocommit = True
        db.cur.execute(_CREATE_DATABASE_SQL.format(dbname=dbname))
        db.close()

        db = cls(dbname=dbname)
        db.conn.autocommit = True
        db.cur.execute(cls._CREATE_RAW_TABLE_SQL)
        db.close()
        logger.info(f"Create raw database {dbname} successfully.")

    def __init__(self, dbname) -> None:
        self.conn = psycopg.connect(user="postgres", dbname=dbname, port=self.PORT)
        self.cur = self.conn.cursor(row_factory=tuple_row)

    def close(self) -> None:
        """
        关闭 Database 实例。
        """
        self.cur.close()
        self.conn.close()

    def insert_contents(self, source_ids: list[str], contents: list[str]) -> None:
        """
        插入数据。已存在 source_id 时会更新。
        """
        if len(source_ids) != len(contents):
            raise ValueError(f"source_ids and contents length mismatch. {len(source_ids)} {len(contents)}")

        sql = (f'INSERT INTO raw (source_id, content) VALUES (%s, %s)'
               f'ON CONFLICT (source_id) DO UPDATE SET content = EXCLUDED.content;')
        try:
            values = list(zip(source_ids, contents))
            self.cur.executemany(sql, values)
            self.conn.commit()
            logger.info(f"Inserted {len(contents)} contents.")
        except Exception:
            self.conn.rollback()
            raise

    def select_all_source_ids(self) -> list[str]:
        sql_query = "SELECT source_id FROM raw;"
        self.cur.execute(sql_query)
        rows = self.cur.fetchall()
        source_ids = [r[0] for r in rows]
        logger.info(f"Got {len(source_ids)} source ids.")
        return source_ids

    def select_contents(self, source_ids: list[str]) -> list[str]:
        if not source_ids:
            return []

        sql_query = "SELECT source_id, content FROM raw WHERE source_id = ANY(%s);"
        self.cur.execute(sql_query, [list(source_ids)])
        rows_dict = {r[0]: r[1] for r in self.cur.fetchall()}
        contents = [rows_dict.get(sid, "") for sid in source_ids]
        logger.info(f"Got {len(contents)} contents.")
        return contents

