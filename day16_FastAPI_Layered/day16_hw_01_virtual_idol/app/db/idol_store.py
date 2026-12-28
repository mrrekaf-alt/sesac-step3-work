import json
import sqlite3


def _to_idol(row: sqlite3.Row) -> dict:
    idol = dict(row)
    idol["likes"] = json.loads(idol["likes"])
    return idol


def list_idols(connection: sqlite3.Connection) -> list[dict]:
    rows = connection.execute(
        "SELECT idol_number, name, image FROM idols ORDER BY idol_number"
    ).fetchall()
    return [
        {
            "idol_number": row["idol_number"],
            "name": row["name"],
            "image_url": f"/profiles/{row['image']}",
        }
        for row in rows
    ]


def get_idol(connection: sqlite3.Connection, idol_number: int) -> dict | None:
    row = connection.execute(
        "SELECT * FROM idols WHERE idol_number = ?",
        (idol_number,),
    ).fetchone()
    if row is None:
        return None

    idol = _to_idol(row)
    idol["image_url"] = f"/profiles/{idol.pop('image')}"
    return idol
