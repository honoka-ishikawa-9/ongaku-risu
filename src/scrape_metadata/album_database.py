import atexit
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
from src.external import init_pgdata, pg_ctl_start, is_pgdata_inited


class AlbumDatabase:

    _CREATE_ALBUM_TABLE_SQL = """
    CREATE TABLE album (
        id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        source_id TEXT NOT NULL,
        catalognumber TEXT NOT NULL,
        date TEXT NOT NULL,
        album TEXT NOT NULL,
        tracks_json TEXT NOT NULL,
        links TEXT[] NOT NULL,
        _date_int INTEGER NOT NULL,
        _tracks_count INTEGER NOT NULL,
        _track_titles TEXT NOT NULL,
        _track_artists TEXT NOT NULL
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

    def __init__(self, pgdata: str, port: int, dbname: str, auto_create: bool = True) -> None:
        init_pgdata(pgdata, port=port)
        pg_ctl_start(pgdata)

        # create database if not exist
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

        # create table if not exist
        self.conn = psycopg.connect(user="postgres", dbname=dbname, port=port)
        self.conn.autocommit = True
        self.cur = self.conn.cursor(row_factory=tuple_row)

        self.cur.execute("SELECT tablename FROM pg_tables;")
        names = set(r[0] for r in self.cur.fetchall())
        logger.info(f"List tables. {pgdata, port, dbname} {names}")

        if "album" not in names:
            self.cur.execute('CREATE EXTENSION IF NOT EXISTS pg_trgm;')
            self.cur.execute(self._CREATE_ALBUM_TABLE_SQL)
            self.cur.execute(self._CREATE_ALBUM_INDEX_SQL)

        atexit.register(self.close)

    def close(self) -> None:
        self.cur.close()
        self.conn.close()

    def insert_albums(self, source_ids: list[str], albums: list[Album]) -> None:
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

    def select_source_ids(self) -> list[str]:
        sql_query = "SELECT source_id FROM album;"
        self.cur.execute(sql_query)
        rows = self.cur.fetchall()
        source_ids = [r[0] for r in rows]
        logger.info(f"Got {len(source_ids)} source ids.")
        return source_ids

    def select_albums(
            self,
            filter_source_id: str = "",
            filter_catalognumber: str = "",
            filter_date: str = "",
            filter_album: str = "",
            filter_date_int: int = 0,
            filter_tracks_count: int = 0,
            filter_track_titles: str = "",
            filter_track_artists: str = "",
            order_catalognumber: str = "",
            order_album: str = "",
            order_track_titles: str = "",
            order_track_artists: str = "",
            limit: int = 50) -> list[Album]:

        filters = (filter_source_id, filter_catalognumber, filter_date, filter_album, 
                   filter_date_int, filter_tracks_count, filter_track_titles, filter_track_artists)
        if not any(filters):
            raise ValueError("No valid filter conditions.")

        where_clauses = []
        order_clauses = []
        query_params = []

        # completely equal filter
        vals = (filter_source_id, filter_tracks_count)
        for col, v in zip(itemgetter(0, 7)(self.COLUMNS), vals):
            if v:
                where_clauses.append(f"{col} = %s")
                query_params.append(v)

        # including filter
        vals = (filter_catalognumber, filter_date, filter_album, filter_track_titles, filter_track_artists)
        for col, v in zip(itemgetter(1, 2, 3, 8, 9)(self.COLUMNS), vals):
            if v:
                where_clauses.append(f"{col} ILIKE %s")
                query_params.append(f"%{v}%")

        # date_int filter
        if filter_date_int:
            where_clauses.append("_date_int BETWEEN %s AND %s")
            query_params.extend([filter_date_int - 365, filter_date_int + 365])

        # order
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

