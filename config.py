import os

# --- TELEGRAM API & BOT CONFIG ---
API_ID = int(os.environ.get("API_ID", 31980984))
API_HASH = os.environ.get("API_HASH", "a61358dd3cd8c3a56cd53d9ddd8a0c67")
BOT_TOKEN = os.environ.get("BOT_TOKEN", "8709782891:AAHhT65venvu-KbJO8Q7zJoBcMXNdrj7deo")

# --- LOGS, BROADCAST & DATABASE ---
LOG_GROUP = int(os.environ.get("LOG_GROUP", -1003947649552))
LOG_GROUP_ID = LOG_GROUP  # Alias for string_session.py compatibility
BROADCAST_CHANNEL = os.environ.get("BROADCAST_CHANNEL", "").strip()  # Optional: @channel or -100...

# --- BUTTON COLORS (Pyrofork style support) ---
BUTTON_STYLE_SUPPORT = os.environ.get("BUTTON_STYLE_SUPPORT", "1").lower() in ("1", "true", "yes")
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

MONGO_URL = os.environ.get(
    "MONGO_URL",
    "mongodb+srv://gyt31202_db_user:B3WGTyQXfiu4N17D@nova.xrm7mhz.mongodb.net/nova_bot?retryWrites=true&w=majority",
)
DB_NAME = os.environ.get("DB_NAME", "nova_bot")

# --- CHANNELS, MEDIA & OWNER ---
UPDATE_LINK = os.environ.get("UPDATE_LINK", "https://t.me/NovaBot_Update")
SUPPORT_LINK = os.environ.get("SUPPORT_LINK", "https://t.me/+C7gu3hgdX3ljNTZh")
SUPPORT = os.environ.get("SUPPORT", SUPPORT_LINK).strip()
HELP_LINK = os.environ.get("HELP_LINK", "").strip()

START_IMG = os.environ.get(
    "START_IMG",
    "https://graph.org/file/422440e09d466500f2c93-953253772b0d8d2bfc.jpg",
)
START_VIDEO = os.environ.get("START_VIDEO", "https://files.catbox.moe/4ipodj.jpg")
ALIVE_IMG = os.environ.get(
    "ALIVE_IMG",
    "https://files.catbox.moe/4ipodj.jpg",
)
OWNER_ID = int(os.environ.get("OWNER_ID", 8724182918))
OWNER_USERNAME = os.environ.get("OWNER_USERNAME", "@CoderNova")

# --- WEB SERVER ---
PORT = int(os.environ.get("PORT", 8080))
