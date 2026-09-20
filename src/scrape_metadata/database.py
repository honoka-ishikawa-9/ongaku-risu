from operator import itemgetter
from typing import Any

import orjson
import psycopg
from attrs import asdict
from cattrs import Converter
from psycopg.rows import tuple_row

from src.core.basemodel_similarity import date_str_to_int, extract_track_titles, extract_track_artists
from src.core.basemodels import Album
from src.core.logger import logger

_CREATE_DATABASE_SQL = "CREATE DATABASE {dbname};"

_CREATE_PGTRGM_SQL = "CREATE EXTENSION IF NOT EXISTS pg_trgm;"


class AlbumDatabase:

    PORT = 55431

    # source_id not UNIQUE
    _CREATE_ALBUM_TABLE_SQL = """
    CREATE TABLE album (
        id SERIAL PRIMARY KEY,
        source_id VARCHAR(255) NOT NULL,
        catalognumber TEXT NOT NULL DEFAULT '',
        date VARCHAR(255) NOT NULL DEFAULT '',
        album TEXT NOT NULL DEFAULT '',
        tracks_json TEXT NOT NULL DEFAULT '',
        links TEXT[] NOT NULL DEFAULT '{}',
        _date_int INTEGER NOT NULL DEFAULT 0,
        _tracks_count INTEGER NOT NULL DEFAULT 0,
        _track_titles TEXT NOT NULL DEFAULT '',
        _track_artists TEXT NOT NULL DEFAULT ''
    );
    """

    _CREATE_ALBUM_INDEX_SQL = """
    CREATE INDEX idx_album_source_id ON album(source_id);
    CREATE INDEX idx_album_tracks_count ON album(_tracks_count);
    CREATE INDEX idx_album_date_int ON album(_date_int);

    CREATE INDEX idx_album_catalognumber_trgm ON album USING gin (catalognumber gin_trgm_ops);
    CREATE INDEX idx_album_date_trgm ON album USING gin (date gin_trgm_ops);
    CREATE INDEX idx_album_album_trgm ON album USING gin (album gin_trgm_ops);
    CREATE INDEX idx_album_track_titles_trgm ON album USING gin (_track_titles gin_trgm_ops);
    CREATE INDEX idx_album_track_artists_trgm ON album USING gin (_track_artists gin_trgm_ops);
    """

    COLUMNS = ["source_id", "catalognumber", "date", "album", "tracks_json", "links", 
               "_date_int", "_tracks_count", "_track_titles", "_track_artists"]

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
    def create_album_database(cls, dbname: str, exist_ok: bool = True) -> None:
        """
        创建专辑数据库。

        :param exist_ok: 已经存在数据库则直接返回
        """
        if dbname in cls.list_album_databases():
            msg = f"Album database already exist. {dbname}"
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
        db.cur.execute(_CREATE_PGTRGM_SQL)
        db.cur.execute(cls._CREATE_ALBUM_TABLE_SQL)
        db.cur.execute(cls._CREATE_ALBUM_INDEX_SQL)
        db.close()
        logger.info(f"Create album database {dbname} successfully.")

    def __init__(self, dbname) -> None:
        self.conn = psycopg.connect(user="postgres", dbname=dbname, port=self.PORT)
        self.cur = self.conn.cursor(row_factory=tuple_row)

    def close(self) -> None:
        """
        关闭 Database 实例。
        """
        self.cur.close()
        self.conn.close()

    def insert_albums(self, source_ids: list[str], albums: list[Album]) -> None:
        """
        插入数据。
        """
        if len(source_ids) != len(albums):
            raise ValueError(f"source_ids and albums length mismatch. {len(source_ids)} {len(albums)}")

        sql = f'INSERT INTO album ({", ".join(self.COLUMNS)}) VALUES ({", ".join(["%s"]*len(self.COLUMNS))});'
        try:
            values = [self._album_to_record(sid, a) for sid, a in zip(source_ids, albums)]
            self.cur.executemany(sql, values)
            self.conn.commit()
            logger.info(f"Inserted {len(albums)} albums.")
        except Exception:
            self.conn.rollback()
            raise

    def select_all_source_ids(self) -> list[str]:
        sql_query = "SELECT source_id FROM album;"
        self.cur.execute(sql_query)
        rows = self.cur.fetchall()
        source_ids = [r[0] for r in rows]
        logger.info(f"Got {len(source_ids)} source ids.")
        return source_ids

    def select_albums(
            self,
            filter_source_id: str = None,
            filter_catalognumber: str = None,
            filter_date: str = None,
            filter_album: str = None,
            filter_date_int: int = None,
            filter_tracks_count: int = None,
            filter_track_titles: str = None,
            filter_track_artists: str = None,
            order_catalognumber: str = None,
            order_album: str = None,
            order_track_titles: str = None,
            order_track_artists: str = None,
            limit: int = 50) -> list[Album]:
        """
        查询数据。

        :return albums: Album 模型列表
        """

        filters = (filter_source_id, filter_catalognumber, filter_date, filter_album, 
                   filter_date_int, filter_tracks_count, filter_track_titles, filter_track_artists)
        if not any(filters):
            raise ValueError("No valid filter conditions.")

        where_clauses = []
        order_clauses = []
        query_params = []

        # 相等过滤
        vals = (filter_source_id, filter_tracks_count)
        for col, v in zip(itemgetter(0, 7)(self.COLUMNS), vals):
            if v:
                where_clauses.append(f"{col} = %s")
                query_params.append(v)

        # 包含过滤
        vals = (filter_catalognumber, filter_date, filter_album, filter_track_titles, filter_track_artists)
        for col, v in zip(itemgetter(1, 2, 3, 8, 9)(self.COLUMNS), vals):
            if v:
                where_clauses.append(f"{col} ILIKE %s")
                query_params.append(f"%{v}%")

        # date_int 过滤
        if filter_date_int:
            where_clauses.append("_date_int BETWEEN %s AND %s")
            query_params.extend([filter_date_int - 365, filter_date_int + 365])

        # 排序
        vals = (order_catalognumber, order_album, order_track_titles, order_track_artists)
        for col, v in zip(itemgetter(1, 3, 8, 9)(self.COLUMNS), vals):
            if v:
                order_clauses.append(f"similarity({col}, %s)")
                query_params.append(v)

        sql_query = "SELECT * FROM album"

        if where_clauses:
            sql_query += " WHERE " + " AND ".join(where_clauses)

        if order_clauses:
            sql_query += f" ORDER BY ({' + '.join(order_clauses)}) DESC"

        sql_query += f" LIMIT {limit};"

        logger.info("Executing query: " + sql_query.replace("%s", "{}").format(*[repr(p) for p in query_params]))

        self.cur.execute(sql_query, query_params)
        records = self.cur.fetchall()

        albums = list(map(self._record_to_album, records))

        logger.info(f"Got {len(albums)} albums.")
        return albums

    # 内部方法

    @staticmethod
    def _album_to_record(source_id: str, album: Album) -> tuple[Any, ...]:
        return (
            source_id,
            album.catalognumber,
            album.date,
            album.album,
            orjson.dumps(asdict(album)["tracks"]).decode("utf-8"),
            list(album.links),
            date_str_to_int(album.date),
            len(album.tracks),
            extract_track_titles(album),
            extract_track_artists(album)
        )

    _converter = Converter()

    @staticmethod
    def _record_to_album(record: tuple[Any, ...]) -> Album:
        data = {
            "catalognumber": record[2],
            "date": record[3],
            "album": record[4],
            "tracks": orjson.loads(record[5]),
            "links": list(record[6])
        }
        return AlbumDatabase._converter.structure(data, Album)

