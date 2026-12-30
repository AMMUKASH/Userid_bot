import os

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


def _parse_ids(raw: str) -> set[int]:
    ids: set[int] = set()
    for part in (raw or "").split(","):
        part = part.strip()
        if part.isdigit():
            ids.add(int(part))
    return ids


# --- TELEGRAM API & BOT CONFIG ---
API_ID: int = int(os.environ.get("API_ID", os.getenv("API_ID", "0")))
API_HASH: str = os.environ.get("API_HASH", os.getenv("API_HASH", ""))
BOT_TOKEN: str = os.environ.get("BOT_TOKEN", os.getenv("BOT_TOKEN", ""))

OWNER_ID: int = int(os.environ.get("OWNER_ID", "8724182918"))
OWNER_USERNAME: str = os.environ.get("OWNER_USERNAME", "@CoderNova")
BOT_USERNAME: str = os.environ.get("BOT_USERNAME", "@Novamssbot")

# --- LOGS, BROADCAST & DATABASE ---
LOG_GROUP: int = int(os.environ.get("LOG_GROUP", "-1003947649552"))
LOG_GROUP_ID: int = LOG_GROUP
BROADCAST_CHANNEL: str = os.environ.get("BROADCAST_CHANNEL", "").strip()

MONGO_URI: str = os.getenv("MONGO_URI") or os.environ.get("MONGO_URL", "")
MONGO_DB_NAME: str = os.getenv("MONGO_DB_NAME") or os.environ.get("DB_NAME", "nova_bot")

# --- BUTTON COLORS (Pyrofork style support) ---
BUTTON_STYLE_SUPPORT: bool = os.environ.get("BUTTON_STYLE_SUPPORT", "1").lower() in ("1", "true", "yes")
BUTTON_COLORS = {
    "add_account": os.environ.get("BTN_ADD_ACCOUNT_STYLE", "success"),
    "help": os.environ.get("BTN_HELP_STYLE", "primary"),
    "guide": os.environ.get("BTN_GUIDE_STYLE", "primary"),
    "string_session": os.environ.get("BTN_STRING_SESSION_STYLE", "success"),
    "owner": os.environ.get("BTN_OWNER_STYLE", "danger"),
    "updates": os.environ.get("BTN_UPDATES_STYLE", "primary"),
    "support": os.environ.get("BTN_SUPPORT_STYLE", "primary"),
    "back": os.environ.get("BTN_BACK_STYLE", "primary"),
    "cancel": os.environ.get("BTN_CANCEL_STYLE", "danger"),
    "telethon": os.environ.get("BTN_TELETHON_STYLE", "primary"),
    "pyrogram": os.environ.get("BTN_PYROGRAM_STYLE", "danger"),
    "v1": os.environ.get("BTN_V1_STYLE", "success"),
    "v2": os.environ.get("BTN_V2_STYLE", "primary"),
}

# --- CHANNELS, MEDIA & OWNER ---
UPDATE_LINK: str = os.environ.get("UPDATE_LINK", "https://t.me/NovaBot_Update")
SUPPORT_LINK: str = os.environ.get("SUPPORT_LINK", "https://t.me/+C7gu3hgdX3ljNTZh")
SUPPORT: str = os.environ.get("SUPPORT", SUPPORT_LINK).strip()
HELP_LINK: str = os.environ.get("HELP_LINK", "").strip()

START_IMG_URL: str = os.getenv("START_IMG_URL", "https://files.catbox.moe/rk54x0.jpg")
START_VIDEO: str = os.environ.get("START_VIDEO", "https://files.catbox.moe/s10y57.mp4")
ALIVE_IMG: str = os.environ.get("ALIVE_IMG", "https://files.catbox.moe/4ipodj.jpg")

# --- REPORT PACING & LIMITS ---
REPORTS_PER_ACCOUNT: int = int(os.getenv("REPORTS_PER_ACCOUNT", "50"))
MAX_CONCURRENT_ACCOUNTS: int = int(os.getenv("MAX_CONCURRENT_ACCOUNTS", "1"))
REPORT_INTERVAL_SECONDS: float = float(os.getenv("REPORT_INTERVAL_SECONDS", "3.0"))

MIN_REPORT_DELAY: float = float(os.getenv("MIN_REPORT_DELAY", "3.0"))
MAX_REPORT_DELAY: float = float(os.getenv("MAX_REPORT_DELAY", "3.0"))
LONG_PAUSE_EVERY: int = int(os.getenv("LONG_PAUSE_EVERY", "0"))
LONG_PAUSE_MIN: float = float(os.getenv("LONG_PAUSE_MIN", "0.0"))
LONG_PAUSE_MAX: float = float(os.getenv("LONG_PAUSE_MAX", "0.0"))

INTER_LINK_MIN_DELAY: float = float(os.getenv("INTER_LINK_MIN_DELAY", "3.0"))
INTER_LINK_MAX_DELAY: float = float(os.getenv("INTER_LINK_MAX_DELAY", "3.0"))

INITIAL_SUDO_IDS: set[int] = _parse_ids(os.getenv("SUDO_IDS", ""))

# --- WEB SERVER ---
PORT: int = int(os.getenv("PORT", os.environ.get("PORT", "10000")))
