"""Versioned database migrations (applied by bot/db/migrate.py)."""

from __future__ import annotations

from typing import Protocol

import aiosqlite

from . import (
    m002_paid_cost,
    m003_orders_enabled,
    m004_user_names,
    m005_roulette,
    m006_minigames_bank,
    m007_races,
    m008_cards,
    m009_elsa_mythic,
    m010_card_asset_urls,
    m011_series_card_back,
    m012_cards_enabled,
    m013_draws_fifo,
    m014_anim_speed,
    m015_draw001_cost,
    m016_classic_series,
    m017_polls,
    m018_fishing,
    m019_fishing_week_rewards,
    m020_series_summer_2026,
    m021_fishing_week_rewards_v2,
    m022_queue_provider,
    m023_steal_meta,
    m024_block_ym_explicit,
    m025_fishing_day_items,
    m026_fishing_steal_safe,
    m027_draw_stats,
    m028_steal_rework,
    m029_queue_limits,
    m030_sr_cost,
    m031_fishing_settings,
    m032_fishing_events,
    m033_fishing_grant_log,
    m034_daycycle_meta,
    m035_fishing_trophies,
    m036_princess_events,
    m037_draw_templates,
    m038_messaging,
    m039_series_villains,
    m040_series_halloween_2026,
    m041_series_new_year_2026,
    m042_rename_new_year_2027,
)


class Migration(Protocol):
    VERSION: int
    DESCRIPTION: str

    async def upgrade(self, conn: aiosqlite.Connection) -> None: ...


MIGRATIONS: list[Migration] = [
    m002_paid_cost,
    m003_orders_enabled,
    m004_user_names,
    m005_roulette,
    m006_minigames_bank,
    m007_races,
    m008_cards,
    m009_elsa_mythic,
    m010_card_asset_urls,
    m011_series_card_back,
    m012_cards_enabled,
    m013_draws_fifo,
    m014_anim_speed,
    m015_draw001_cost,
    m016_classic_series,
    m017_polls,
    m018_fishing,
    m019_fishing_week_rewards,
    m020_series_summer_2026,
    m021_fishing_week_rewards_v2,
    m022_queue_provider,
    m023_steal_meta,
    m024_block_ym_explicit,
    m025_fishing_day_items,
    m026_fishing_steal_safe,
    m027_draw_stats,
    m028_steal_rework,
    m029_queue_limits,
    m030_sr_cost,
    m031_fishing_settings,
    m032_fishing_events,
    m033_fishing_grant_log,
    m034_daycycle_meta,
    m035_fishing_trophies,
    m036_princess_events,
    m037_draw_templates,
    m038_messaging,
    m039_series_villains,
    m040_series_halloween_2026,
    m041_series_new_year_2026,
    m042_rename_new_year_2027,
]
