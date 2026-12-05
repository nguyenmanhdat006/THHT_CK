import psycopg
from psycopg.rows import dict_row

from common.config import PG


def connect(dbname):
    return psycopg.connect(dbname=dbname, row_factory=dict_row, **PG)
