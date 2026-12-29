"""Rename the New Year series in place, including existing collections."""

import json

import aiosqlite

from . import m041_series_new_year_2026 as old
from .m009_elsa_mythic import portrait_path

VERSION = 42
DESCRIPTION = "Новогодний 2027: переименование серии, карт, бустера и тиража"

_SERIES_ID = "new_year_2027"
_BOOSTER_ID = "new_year_2027"
_DRAW_ID = "draw-new_year_2027-001"
_NAME = "Новогодний 2027"
_CARDS = {cid: cid.replace("_ny2026", "_ny2027") for cid, *_ in old._CATALOG}


async def upgrade(conn: aiosqlite.Connection) -> None:
    # Database.open uses autocommit. Keep the key changes and the runner's
    # schema_version update in one transaction, with FK checks at commit.
    if not conn.in_transaction:
        await conn.execute("BEGIN IMMEDIATE")
    await conn.execute("PRAGMA defer_foreign_keys = ON")
    await conn.execute(
        "UPDATE card_series SET id=?, name=?, card_back_id=? WHERE id=?",
        (_SERIES_ID, _NAME, "card-back-new_year_2027", old._SERIES_ID),
    )
    await conn.execute(
        "UPDATE cards SET series_id=? WHERE series_id=?", (_SERIES_ID, old._SERIES_ID)
    )
    await conn.executemany(
        "UPDATE cards SET id=?, name=replace(name, 'НГ26', 'НГ27'), image_url=? WHERE id=?",
        [(new, portrait_path(new), cid) for cid, new in _CARDS.items()],
    )
    for table in ("booster_pool", "user_cards", "draw_card_stats"):
        await conn.executemany(
            f"UPDATE {table} SET card_id=? WHERE card_id=?",
            [(new, cid) for cid, new in _CARDS.items()],
        )

    await conn.execute(
        "UPDATE boosters SET id=?, name=? WHERE id=?", (_BOOSTER_ID, _NAME, old._BOOSTER_ID)
    )
    await conn.execute(
        "UPDATE user_cards SET booster_name=? WHERE booster_id=? AND booster_name=?",
        (_NAME, old._BOOSTER_ID, old._BOOSTER_NAME),
    )
    for table in ("booster_pool", "draws", "draw_templates", "user_cards", "booster_openings"):
        await conn.execute(
            f"UPDATE {table} SET booster_id=? WHERE booster_id=?", (_BOOSTER_ID, old._BOOSTER_ID)
        )
    for table, column in (
        ("draws", "id"),
        ("draw_templates", "planned_draw_id"),
        ("user_cards", "draw_id"),
        ("booster_openings", "draw_id"),
        ("draw_user_stats", "draw_id"),
        ("draw_card_stats", "draw_id"),
    ):
        await conn.execute(
            f"UPDATE {table} SET {column}=? WHERE {column}=?", (_DRAW_ID, old._DRAW_ID)
        )

    # Cards may have been used in other boosters too.
    rows = await conn.execute_fetchall(
        "SELECT opening_id, cards_rolled FROM booster_openings WHERE instr(cards_rolled, '_ny2026')"
    )
    for opening_id, raw in rows:
        try:
            rolled = json.loads(raw)
        except json.JSONDecodeError:
            continue  # Preserve unreadable legacy records as-is.
        if not isinstance(rolled, list):
            continue
        changed = False
        for item in rolled:
            cid = item.get("card_id") if isinstance(item, dict) else None
            if isinstance(cid, str) and cid in _CARDS:
                item["card_id"] = _CARDS[cid]
                changed = True
        if changed:
            await conn.execute(
                "UPDATE booster_openings SET cards_rolled=? WHERE opening_id=?",
                (json.dumps(rolled, ensure_ascii=False), opening_id),
            )
