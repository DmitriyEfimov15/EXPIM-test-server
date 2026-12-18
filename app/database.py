from pathlib import Path

ROOT = Path(__file__).parent


def rows(db, sql, **params):
    return [dict(row) for row in db.exec_driver_sql(sql, params).mappings()]
