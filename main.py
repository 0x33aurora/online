"""
main.py — Entry point chạy tất cả self-bot đồng thời.

Cách dùng:
    python main.py

Config format mới (config.json):
    - "defaults": settings mặc định cho tất cả account
    - "accounts": danh sách account, mỗi account có token, channel_ids, và settings riêng

Override bằng biến môi trường (fallback cho Docker):
    DISCORD_CHANNEL_ID=123 DISCORD_TOKENS=tok1,tok2 python main.py
"""

import json
import asyncio
import logging
import os
import sys

from selfbot import VoiceSelfBot

# ------------------------------------------------------------------
# Logging
# ------------------------------------------------------------------

LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
os.makedirs(LOG_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(os.path.join(LOG_DIR, "bot.log"), encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)


# ------------------------------------------------------------------
# Config
# ------------------------------------------------------------------

def load_config() -> list[dict]:
    """
    Đọc config từ config.json (format mới: per-account).
    Hỗ trợ fallback bằng env var cho Docker deploy nhanh.

    Trả về list[dict], mỗi dict là 1 account với đầy đủ settings đã merge.
    """
    config_path = os.path.join(os.path.dirname(__file__), "config.json")

    with open(config_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    defaults = cfg.get("defaults", {})
    accounts = cfg.get("accounts", [])

    # ---- Fallback: env var override (Docker / CI) ----
    env_tokens = os.environ.get("DISCORD_TOKENS")
    env_channel = os.environ.get("DISCORD_CHANNEL_ID")

    if env_tokens and not accounts:
        # Nếu config.json không có accounts nhưng có env var → tạo từ env
        tokens = [t.strip() for t in env_tokens.split(",") if t.strip()]
        channel_ids = [int(env_channel)] if env_channel else []
        accounts = [{"token": t, "channel_ids": channel_ids} for t in tokens]
    elif env_tokens:
        # Override token cho accounts hiện tại (theo thứ tự)
        tokens = [t.strip() for t in env_tokens.split(",") if t.strip()]
        for i, token in enumerate(tokens):
            if i < len(accounts):
                accounts[i]["token"] = token
            else:
                channel_ids = [int(env_channel)] if env_channel else []
                accounts.append({"token": token, "channel_ids": channel_ids})

    # ---- Merge defaults vào mỗi account ----
    merged_accounts = []
    for acc in accounts:
        merged = {**defaults, **acc}
        # Đảm bảo channel_ids luôn là list
        if "channel_ids" not in merged:
            merged["channel_ids"] = []
        if isinstance(merged["channel_ids"], int):
            merged["channel_ids"] = [merged["channel_ids"]]
        merged_accounts.append(merged)

    return merged_accounts


# ------------------------------------------------------------------
# Main
# ------------------------------------------------------------------

async def run_all(accounts: list[dict]):
    if not accounts:
        logger.error("Không có account nào trong config!")
        return

    startup_delay = accounts[0].get("startup_delay_seconds", 2)

    logger.info("🚀 Khởi động %d self-bot(s)", len(accounts))

    bots = []
    tasks = []

    for idx, acc in enumerate(accounts):
        channel_ids = acc["channel_ids"]
        token = acc["token"]

        # Settings cho bot = tất cả fields trừ token và channel_ids
        settings = {k: v for k, v in acc.items() if k not in ("token", "channel_ids")}

        bot = VoiceSelfBot(
            token=token,
            channel_ids=channel_ids,
            index=idx,
            settings=settings,
        )
        bots.append(bot)

        logger.info(
            "  📋 Account#%d: %d channel(s), status=%s, activity=%s '%s'",
            idx + 1,
            len(channel_ids),
            settings.get("status", "online"),
            settings.get("activity_type", "listening"),
            settings.get("activity_name", "lofi"),
        )

        # Lệch pha thời gian khởi động để tránh đăng nhập đồng thời
        delay = idx * startup_delay
        tasks.append(bot.start_with_delay(delay))

    results = await asyncio.gather(*tasks, return_exceptions=True)

    for idx, result in enumerate(results):
        if isinstance(result, Exception):
            logger.error("Account#%d gặp lỗi: %s", idx + 1, result)


def main():
    accounts = load_config()
    try:
        asyncio.run(run_all(accounts))
    except KeyboardInterrupt:
        logger.info("🛑 Đã dừng bởi người dùng")


if __name__ == "__main__":
    main()
