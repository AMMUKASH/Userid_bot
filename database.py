from motor.motor_asyncio import AsyncIOMotorClient
import config

_mongo_url = (getattr(config, "MONGO_URL", "") or "").strip()
if not _mongo_url:
    raise RuntimeError("MONGO_URL is empty. Set MONGO_URL in Render Environment variables.")

mongo_client = AsyncIOMotorClient(_mongo_url, serverSelectionTimeoutMS=10000)
db = mongo_client[config.DB_NAME]

accounts_col = db["accounts"]
users_col = db["users"]

ACTIVE_CLIENTS = {}  # user_id -> Pyrogram Client
LOGIN_STATES = {}    # user_id -> dict

BOT_SETTINGS = {
    "antispam": False,
    "antiforward": False,
    "safemode": True,
    "loginalert": True,
    "afk_count": 0,
    "afk_since": None,
    "auto_replies": {"hi": "ʜᴇʟʟᴏ! ɪ ᴀᴍ ᴄᴜʀʀᴇɴᴛʟʏ ʙᴜsʏ, ᴡɪʟʟ ʀᴇᴘʟʏ sᴏᴏɴ."},
}

UB_STATE = {
    "saved_profile": {},
    "dm_privacy": False,
    "approved_dms": set(),
    "vc_logger": False,
    "afk": False,
    "afk_reason": "",
    "autoseen": False,
    "nightmode": False,
    "tag_active": False,
    "realchat_chats": set(),
    "accounts": [],
}


async def upsert_user(user_id: int, name: str, username: str | None):
    await users_col.update_one(
        {"user_id": user_id},
        {"$set": {"name": name, "username": username}},
        upsert=True,
    )


async def get_all_users():
    cursor = users_col.find({})
    return await cursor.to_list(length=None)


async def save_account(acc_data: dict | None = None, **kwargs):
    if acc_data is None:
        acc_data = kwargs
    user_id = acc_data.get("user_id") or acc_data.get("owner_id")
    if user_id is None:
        raise ValueError("save_account requires 'user_id' or 'owner_id'.")

    payload = {**acc_data, "user_id": user_id}
    await accounts_col.update_one(
        {"user_id": user_id},
        {"$set": payload},
        upsert=True,
    )


async def get_all_accounts():
    cursor = accounts_col.find({}).sort("_id", 1)
    return await cursor.to_list(length=None)


async def mark_account_invalid(acc_id, reason: str):
    await accounts_col.update_one(
        {"_id": acc_id},
        {
            "$set": {
                "status": "invalid_session",
                "session_error": reason,
                "string": "",
                "session_string": "",
            }
        },
    )


async def delete_account(user_id: int):
    await accounts_col.delete_one({"user_id": user_id})


async def delete_all_accounts():
    await accounts_col.delete_many({})
