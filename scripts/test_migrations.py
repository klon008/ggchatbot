"""Test migration paths from legacy schema versions (run: python scripts/test_migrations.py)."""
from __future__ import annotations

import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import aiosqlite

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bot.db.migrate import get_schema_version, run_migrations
from bot.db.migrations import MIGRATIONS
from bot.db.schema import SCHEMA_VERSION, TABLES_SQL, init_schema

LEGACY = {
    1: """
        CREATE TABLE schema_version (id INTEGER PRIMARY KEY CHECK (id = 1), version INTEGER NOT NULL);
        INSERT INTO schema_version VALUES (1, 1);
        CREATE TABLE points (user_id TEXT PRIMARY KEY, balance INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE queue_meta (id INTEGER PRIMARY KEY CHECK (id = 1), current_json TEXT, current_token TEXT, token_counter INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE queue_items (position INTEGER PRIMARY KEY, video_id TEXT NOT NULL, requested_by TEXT NOT NULL, url TEXT NOT NULL, title TEXT NOT NULL DEFAULT '', added_at REAL NOT NULL);
    """,
    2: """
        CREATE TABLE schema_version (id INTEGER PRIMARY KEY CHECK (id = 1), version INTEGER NOT NULL);
        INSERT INTO schema_version VALUES (1, 2);
        CREATE TABLE queue_meta (id INTEGER PRIMARY KEY CHECK (id = 1), current_json TEXT, current_token TEXT, token_counter INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE queue_items (position INTEGER PRIMARY KEY, video_id TEXT NOT NULL, requested_by TEXT NOT NULL, url TEXT NOT NULL, title TEXT NOT NULL DEFAULT '', added_at REAL NOT NULL, paid_cost INTEGER NOT NULL DEFAULT 0);
    """,
    3: """
        CREATE TABLE schema_version (id INTEGER PRIMARY KEY CHECK (id = 1), version INTEGER NOT NULL);
        INSERT INTO schema_version VALUES (1, 3);
        CREATE TABLE queue_meta (id INTEGER PRIMARY KEY CHECK (id = 1), current_json TEXT, current_token TEXT, token_counter INTEGER NOT NULL DEFAULT 1, orders_enabled INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE queue_items (position INTEGER PRIMARY KEY, video_id TEXT NOT NULL, requested_by TEXT NOT NULL, requested_by_name TEXT NOT NULL DEFAULT '', url TEXT NOT NULL, title TEXT NOT NULL DEFAULT '', added_at REAL NOT NULL, paid_cost INTEGER NOT NULL DEFAULT 0);
    """,
    4: """
        CREATE TABLE schema_version (id INTEGER PRIMARY KEY CHECK (id = 1), version INTEGER NOT NULL);
        INSERT INTO schema_version VALUES (1, 4);
        CREATE TABLE user_names (user_id TEXT PRIMARY KEY, user_name TEXT NOT NULL DEFAULT '');
        CREATE TABLE queue_meta (id INTEGER PRIMARY KEY CHECK (id = 1), current_json TEXT, current_token TEXT, token_counter INTEGER NOT NULL DEFAULT 1, orders_enabled INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE queue_items (position INTEGER PRIMARY KEY, video_id TEXT NOT NULL, requested_by TEXT NOT NULL, requested_by_name TEXT NOT NULL DEFAULT '', url TEXT NOT NULL, title TEXT NOT NULL DEFAULT '', added_at REAL NOT NULL, paid_cost INTEGER NOT NULL DEFAULT 0);
    """,
    5: """
        CREATE TABLE schema_version (id INTEGER PRIMARY KEY CHECK (id = 1), version INTEGER NOT NULL);
        INSERT INTO schema_version VALUES (1, 5);
        CREATE TABLE roulette_meta (id INTEGER PRIMARY KEY CHECK (id = 1), auto_enabled INTEGER NOT NULL DEFAULT 1, state TEXT NOT NULL DEFAULT 'IDLE', round_id INTEGER NOT NULL DEFAULT 0, round_opened_at REAL, closes_at REAL, cooldown_until REAL, collect_sec INTEGER NOT NULL DEFAULT 60, cooldown_sec INTEGER NOT NULL DEFAULT 180, last_result TEXT);
        INSERT INTO roulette_meta (id) VALUES (1);
        CREATE TABLE roulette_bets (id INTEGER PRIMARY KEY AUTOINCREMENT, round_id INTEGER NOT NULL, user_id TEXT NOT NULL, user_name TEXT NOT NULL DEFAULT '', amount INTEGER NOT NULL, bet_type TEXT NOT NULL, bet_payload TEXT NOT NULL, UNIQUE (round_id, user_id));
    """,
    6: """
        CREATE TABLE schema_version (id INTEGER PRIMARY KEY CHECK (id = 1), version INTEGER NOT NULL);
        INSERT INTO schema_version VALUES (1, 6);
        CREATE TABLE minigames_bank (id INTEGER PRIMARY KEY CHECK (id = 1), bank INTEGER NOT NULL DEFAULT 0);
        INSERT INTO minigames_bank VALUES (1, 12345);
        CREATE TABLE roulette_meta (id INTEGER PRIMARY KEY CHECK (id = 1), auto_enabled INTEGER NOT NULL DEFAULT 1, state TEXT NOT NULL DEFAULT 'IDLE', round_id INTEGER NOT NULL DEFAULT 0, round_opened_at REAL, closes_at REAL, cooldown_until REAL, collect_sec INTEGER NOT NULL DEFAULT 60, cooldown_sec INTEGER NOT NULL DEFAULT 180, last_result TEXT);
        INSERT INTO roulette_meta (id) VALUES (1);
    """,
}

REQUIRED_TABLES = [
    "minigames_bank",
    "roulette_meta",
    "roulette_bets",
    "races_meta",
    "races_bets",
    "races_lineup",
    "races_princess_stats",
    "draw_user_stats",
    "draw_card_stats",
    "draw_templates",
]


async def check(start_ver: int) -> None:
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    db_path = Path(path)
    try:
        async with aiosqlite.connect(db_path) as conn:
            await conn.executescript(LEGACY[start_ver])
            await conn.commit()
            await init_schema(conn, db_path=db_path)
            ver = await get_schema_version(conn)
            tables = {
                r[0]
                for r in await conn.execute_fetchall(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
            missing = [t for t in REQUIRED_TABLES if t not in tables]
            rcols = {
                r[1] for r in await conn.execute_fetchall("PRAGMA table_info(roulette_meta)")
            }
            bank_row = await conn.execute_fetchall(
                "SELECT bank FROM minigames_bank WHERE id=1"
            )
            if "bank" in rcols:
                raise AssertionError(f"v{start_ver}: roulette_meta still has bank column")
            if missing:
                raise AssertionError(f"v{start_ver}: missing tables {missing}")
            if ver != SCHEMA_VERSION:
                raise AssertionError(f"v{start_ver}: version {ver} != {SCHEMA_VERSION}")
            print(f"[OK] from v{start_ver} -> v{ver}, minigames_bank={bank_row[0][0]}")
    finally:
        db_path.unlink(missing_ok=True)


async def check_new_year_rename() -> None:
    async with aiosqlite.connect(":memory:", isolation_level=None) as conn:
        await conn.execute("PRAGMA foreign_keys=ON")
        await init_schema(conn)
        assert await conn.execute_fetchall(
            "SELECT count(*) FROM cards WHERE series_id='new_year_2027'"
        ) == [(20,)]
    async with aiosqlite.connect(":memory:", isolation_level=None) as conn:
        await conn.execute("PRAGMA foreign_keys=ON")
        await conn.executescript(TABLES_SQL)
        await conn.execute("INSERT INTO schema_version VALUES (1, 40)")
        with patch("bot.db.migrate.MIGRATIONS", [m for m in MIGRATIONS if m.VERSION <= 41]):
            await run_migrations(conn)
        await conn.executescript("""
            UPDATE draws SET cost_points=1234 WHERE id='draw-new_year_2026-001';
            INSERT INTO user_cards VALUES ('u','lilo_ny2026','now','draw-new_year_2026-001',
                'Тираж № 010','new_year_2026','Новогодний 2026');
            INSERT INTO booster_openings VALUES ('o','u','draw-new_year_2026-001',
                'new_year_2026','now',1234,'[{"card_id":"lilo_ny2026","refund":0}]',0);
            INSERT INTO draw_card_stats VALUES ('draw-new_year_2026-001','lilo_ny2026',1,0,1);
            INSERT INTO draw_user_stats VALUES ('draw-new_year_2026-001','u',1,1234,0,0,1);
            INSERT INTO draw_templates VALUES (1,'test','draw-new_year_2026-001',
                'new_year_2026',1234,6,0,'{}','now','now');
        """)
        with patch("bot.db.migrate.MIGRATIONS", [m for m in MIGRATIONS if m.VERSION == 42]):
            assert await run_migrations(conn) == 42
            assert await run_migrations(conn) == 42
        assert not await conn.execute_fetchall("PRAGMA foreign_key_check")
        assert await conn.execute_fetchall("""
            SELECT count(*) FROM booster_pool p JOIN cards c ON p.card_id=c.id
            WHERE p.booster_id='new_year_2027' AND c.series_id='new_year_2027'
              AND c.name LIKE '%НГ27' AND c.image_url='/assets/cards/' || c.id || '.webp'
        """) == [(20,)]
        rows = await conn.execute_fetchall("""
            SELECT d.cost_points, u.booster_name, o.cards_rolled, s.appear_count, a.spent_points
            FROM draws d JOIN user_cards u ON u.draw_id=d.id AND u.booster_id=d.booster_id
            JOIN booster_openings o USING (draw_id,booster_id,user_id)
            JOIN draw_card_stats s USING (draw_id,card_id)
            JOIN draw_user_stats a USING (draw_id,user_id)
            JOIN draw_templates t ON t.planned_draw_id=d.id AND t.booster_id=d.booster_id
            WHERE d.id='draw-new_year_2027-001' AND u.card_id='lilo_ny2027'
        """)
        [(price, name, rolled, appearances, spent)] = rows
        assert (price, name, appearances, spent) == (1234, "Новогодний 2027", 1, 1234)
        assert json.loads(rolled) == [{"card_id": "lilo_ny2027", "refund": 0}]
        print("[OK] v41 -> v42: New Year cards, history, stats and template")


async def main() -> int:
    await check_new_year_rename()
    for ver in sorted(LEGACY):
        await check(ver)
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
