"""Migration 041: серия «Новогодний 2026» + карты + бустер/тираж (series-pack-web)."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import aiosqlite

from .m009_elsa_mythic import portrait_path

VERSION = 41
DESCRIPTION = "Серия new_year_2026: Новогодний 2026, рубашка, карты, бустер+тираж"

_SERIES_ID = "new_year_2026"
_SERIES_NAME = "Новогодний 2026"
_CARD_BACK_ID = "card-back-new_year_2026"
_SERIES_SORT = 1
_BOOSTER_ID = "new_year_2026"
_BOOSTER_NAME = "Новогодний 2026"
_PROMO_URL = None
_DRAW_ID = "draw-new_year_2026-001"
_DRAW_NAME = "Тираж № 010"
_DRAW_STATUS = "queued"
_COST = 8000
_CARDS_PER_OPEN = 6
_DAILY_LIMIT = 0

_CATALOG: list[tuple[str, str, str, int]] = [
    ("lilo_ny2026", "Лило НГ26", "common", 0),
    ("ari_rapu_ny2026", "Ари и Рапунцель НГ26", "uncommon", 1),
    ("meg_herc_ny2026", "Мег и Геркулес НГ26", "rare", 2),
    ("feb_ny2026", "Феб НГ26", "uncommon", 3),
    ("anna_ny2026", "Анна НГ26", "epic", 4),
    ("tarzan_ny2026", "Тарзан НГ26", "uncommon", 5),
    ("baymax_ny2026", "Беймакс НГ26", "uncommon", 6),
    ("helen_parr_ny2026", "Хелен Парр НГ26", "common", 7),
    ("jasmine_ny2026", "Жасмин НГ26", "mythic", 8),
    ("moana_tui_ny2026", "Туи и Моана НГ26", "rare", 9),
    ("shank_ny2026", "Шэнк НГ26", "epic", 10),
    ("isabella_ny2026", "Изабелла НГ26", "common", 11),
    ("kida_milo_ny2026", "Майло и Кида НГ26", "legendary", 12),
    ("elsa_olaf_ny2026", "Эльза и Олаф НГ26", "epic", 13),
    ("tiana_ny2026", "Тиана НГ26", "legendary", 14),
    ("kusko_ny2026", "Куско НГ26", "common", 15),
    ("marshmellow_ny2026", "Маршмеллоу НГ26", "common", 16),
    ("tinkerbell_ny2026", "Динь-Динь НГ26", "common", 17),
    ("mulan_ny2026", "Мулан НГ26", "uncommon", 18),
    ("disgust_ny2026", "Брезгливость НГ26", "rare", 19),
]

_WEIGHTS = {
    "common": 48.0,
    "uncommon": 23.8,
    "rare": 11.9,
    "epic": 4.4,
    "legendary": 2.6,
    "mythic": 0.7,
    "secretRare": 0.0
}


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


async def upgrade(conn: aiosqlite.Connection) -> None:
    await conn.execute(
        """
        INSERT INTO card_series (id, name, sort_order, card_back_id)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            name = excluded.name,
            sort_order = excluded.sort_order,
            card_back_id = excluded.card_back_id
        """,
        (_SERIES_ID, _SERIES_NAME, _SERIES_SORT, _CARD_BACK_ID),
    )

    for card_id, name, rarity, sort_order in _CATALOG:
        await conn.execute(
            """
            INSERT INTO cards (id, series_id, name, rarity, sort_order, image_url)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                series_id = excluded.series_id,
                name = excluded.name,
                rarity = excluded.rarity,
                sort_order = excluded.sort_order,
                image_url = excluded.image_url
            """,
            (
                card_id,
                _SERIES_ID,
                name,
                rarity,
                sort_order,
                portrait_path(card_id),
            ),
        )

    now = _utcnow_iso()
    await conn.execute(
        """
        INSERT INTO boosters (id, name, promo_image_url, created_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            name = excluded.name,
            promo_image_url = excluded.promo_image_url
        """,
        (_BOOSTER_ID, _BOOSTER_NAME, _PROMO_URL, now),
    )

    for card_id, _, _, _ in _CATALOG:
        await conn.execute(
            """
            INSERT OR IGNORE INTO booster_pool (booster_id, card_id)
            VALUES (?, ?)
            """,
            (_BOOSTER_ID, card_id),
        )

    await conn.execute(
        """
        INSERT INTO draws (
            id, booster_id, name, cost_points, cards_per_open,
            rarity_weights, status, daily_limit, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            booster_id = excluded.booster_id,
            name = excluded.name,
            cost_points = excluded.cost_points,
            cards_per_open = excluded.cards_per_open,
            rarity_weights = excluded.rarity_weights,
            daily_limit = excluded.daily_limit
        """,
        (
            _DRAW_ID,
            _BOOSTER_ID,
            _DRAW_NAME,
            _COST,
            _CARDS_PER_OPEN,
            json.dumps(_WEIGHTS, ensure_ascii=False),
            _DRAW_STATUS,
            _DAILY_LIMIT,
            now,
        ),
    )
