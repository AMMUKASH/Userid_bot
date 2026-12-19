import math
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup
import config
from database import get_all_accounts

FSUB_CHANNELS = [
    ("🛒 ɴᴏᴠᴀs sᴛᴏʀᴇ", "Novas_Store", "https://t.me/Novas_Store"),
    ("💻 ɴᴏᴠᴀ ᴄᴏᴅᴇʀ", "Nova_coder", "https://t.me/Nova_coder"),
    ("📢 ɴᴏᴠᴀʙᴏᴛ ᴜᴘᴅᴀᴛᴇ", "NovaBot_Update", "https://t.me/NovaBot_Update"),
]

VALID_STYLES = {"danger", "primary", "success"}


def btn(
    text: str,
    url: str | None = None,
    callback_data: str | None = None,
    style: str | None = None,
) -> InlineKeyboardButton:
    """
    Central button helper with style metadata ('danger' | 'primary' | 'success').
    Standard Pyrogram rejects `style=`, so it stays off kwargs unless a custom
    fork/client explicitly enables BUTTON_STYLE_SUPPORT.
    """
    _style = style if style in VALID_STYLES else None
    kwargs = {}
    if url is not None:
        kwargs["url"] = url
    elif callback_data is not None:
        kwargs["callback_data"] = callback_data

    if getattr(config, "BUTTON_STYLE_SUPPORT", False) and _style:
        kwargs["style"] = _style

    return InlineKeyboardButton(text, **kwargs)


# Button labels sirf Emoji + Name (bina '.' ke) rakhe gaye hain; '.' sirf guide ke andar hai.
COMMAND_GUIDES = {
    "profile": ("👤 ᴘʀᴏꜰɪʟᴇ", "ᴄᴏᴍᴘʟᴇᴛᴇ ᴘʀᴏꜰɪʟᴇ ᴏᴠᴇʀᴠɪᴇᴡ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴘʀᴏꜰɪʟᴇ`"),
    "whois": ("🔍 ᴡʜᴏɪs", "ᴜsᴇʀ ᴋɪ ᴅᴇᴛᴀɪʟᴇᴅ ᴘᴜʙʟɪᴄ ɪɴꜰᴏ ɴɪᴋᴀʟᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴡʜᴏɪs [@ᴜsᴇʀɴᴀᴍᴇ / ɪᴅ / ʀᴇᴘʟʏ]`"),
    "stalk": ("👁️ sᴛᴀʟᴋ", "ᴘᴜʙʟɪᴄ ᴘʀᴏꜰɪʟᴇ ᴄʜᴀɴɢᴇs & ᴅᴄ/sᴛᴀᴛᴜs sᴜᴍᴍᴀʀʏ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.sᴛᴀʟᴋ [@ᴜsᴇʀɴᴀᴍᴇ / ʀᴇᴘʟʏ]`"),
    "history": ("🕒 ʜɪsᴛᴏʀʏ", "ʀᴇᴄᴇɴᴛ ᴄʜᴀᴛ ᴀᴄᴛɪᴠɪᴛʏ sᴜᴍᴍᴀʀʏ ᴅᴇᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ʜɪsᴛᴏʀʏ [ʟɪᴍɪᴛ]`"),
    "afkstats": ("💤 ᴀꜰᴋsᴛᴀᴛs", "ᴀꜰᴋ sᴛᴀᴛɪsᴛɪᴄs ᴀᴜʀ ᴍᴇɴᴛɪᴏɴ ᴄᴏᴜɴᴛ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴀꜰᴋsᴛᴀᴛs`"),
    "myid": ("🆔 ᴍʏɪᴅ", "ᴀᴄᴄᴏᴜɴᴛ, ᴄʜᴀᴛ ᴀᴜʀ ʀᴇᴘʟɪᴇᴅ ᴜsᴇʀ ɪᴅ ᴅᴇᴛᴀɪʟs ᴅᴇᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴍʏɪᴅ`"),
    "emojify": ("✨ ᴇᴍᴏᴊɪꜰʏ", "ᴛᴇxᴛ ᴋᴏ sᴛʏʟɪsʜ ᴇᴍᴏᴊɪ ᴛᴇxᴛ ᴍᴇɪɴ ᴄᴏɴᴠᴇʀᴛ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴇᴍᴏᴊɪꜰʏ <ᴛᴇxᴛ>`"),
    "fontlist": ("🔤 ꜰᴏɴᴛʟɪsᴛ", "ᴀᴠᴀɪʟᴀʙʟᴇ ꜰᴏɴᴛs ʟɪsᴛ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ꜰᴏɴᴛʟɪsᴛ [ᴛᴇxᴛ]`"),
    "qr": ("📱 ǫʀ", "ᴛᴇxᴛ ʏᴀ ʟɪɴᴋ ᴋᴀ ǫʀ ᴄᴏᴅᴇ ɪᴍᴀɢᴇ ʙᴀɴᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ǫʀ <ᴛᴇxᴛ/ʟɪɴᴋ>`"),
    "translate": ("🌐 ᴛʀᴀɴsʟᴀᴛᴇ", "ᴍᴇssᴀɢᴇ ᴋᴏ ᴅᴜsʀɪ ʟᴀɴɢᴜᴀɢᴇ ᴍᴇɪɴ ᴛʀᴀɴsʟᴀᴛᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴛʀᴀɴsʟᴀᴛᴇ <ʟᴀɴɢ> <ᴛᴇxᴛ>`"),
    "security": ("🛡️ sᴇᴄᴜʀɪᴛʏ", "ᴀᴄᴄᴏᴜɴᴛ sᴇᴄᴜʀɪᴛʏ ᴏᴠᴇʀᴠɪᴇᴡ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.sᴇᴄᴜʀɪᴛʏ`"),
    "2fa": ("🔐 2ꜰᴀ", "ᴛᴡᴏ-sᴛᴇᴘ ᴠᴇʀɪꜰɪᴄᴀᴛɪᴏɴ sᴛᴀᴛᴜs ᴄʜᴇᴄᴋ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.2ꜰᴀ`"),
    "sessioncheck": ("💻 sᴇssɪᴏɴᴄʜᴇᴄᴋ", "ᴀᴄᴛɪᴠᴇ sᴇssɪᴏɴs & ᴅᴇᴠɪᴄᴇs ᴄʜᴇᴄᴋ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.sᴇssɪᴏɴᴄʜᴇᴄᴋ`"),
    "loginalert": ("🚨 ʟᴏɢɪɴᴀʟᴇʀᴛ", "ɴᴇᴡ ʟᴏɢɪɴ ɴᴏᴛɪꜰɪᴄᴀᴛɪᴏɴ ᴏɴ/ᴏꜰꜰ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ʟᴏɢɪɴᴀʟᴇʀᴛ [ᴏɴ/ᴏꜰꜰ]`"),
    "antispam": ("🚫 ᴀɴᴛɪsᴘᴀᴍ", "ɪɴᴄᴏᴍɪɴɢ sᴘᴀᴍ ꜰɪʟᴛᴇʀ ᴄᴏɴᴛʀᴏʟ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴀɴᴛɪsᴘᴀᴍ [ᴏɴ/ᴏꜰꜰ]`"),
    "antiforward": ("↪️ ᴀɴᴛɪꜰᴏʀᴡᴀʀᴅ", "ꜰᴏʀᴡᴀʀᴅᴇᴅ ᴍᴇssᴀɢᴇs ꜰɪʟᴛᴇʀ ᴄᴏɴᴛʀᴏʟ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴀɴᴛɪꜰᴏʀᴡᴀʀᴅ [ᴏɴ/ᴏꜰꜰ]`"),
    "blocklist": ("⛔ ʙʟᴏᴄᴋʟɪsᴛ", "ʙʟᴏᴄᴋᴇᴅ ᴜsᴇʀs ᴍᴀɴᴀɢᴇᴍᴇɴᴛ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ʙʟᴏᴄᴋʟɪsᴛ`"),
    "safemode": ("🛟 sᴀꜰᴇᴍᴏᴅᴇ", "sᴀꜰᴇ ᴀᴜᴛᴏᴍᴀᴛɪᴏɴ ᴍᴏᴅᴇ ᴄᴏɴᴛʀᴏʟ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.sᴀꜰᴇᴍᴏᴅᴇ [ᴏɴ/ᴏꜰꜰ]`"),
    "privacycheck": ("🔒 ᴘʀɪᴠᴀᴄʏᴄʜᴇᴄᴋ", "ᴘʀɪᴠᴀᴄʏ sᴇᴛᴛɪɴɢs ᴏᴠᴇʀᴠɪᴇᴡ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴘʀɪᴠᴀᴄʏᴄʜᴇᴄᴋ`"),
    "autoresponse": ("🤖 ᴀᴜᴛᴏʀᴇsᴘᴏɴsᴇ", "ᴄᴜsᴛᴏᴍ ᴀᴜᴛᴏ-ʀᴇᴘʟʏ ʀᴜʟᴇs ᴀᴅᴅ/ʟɪsᴛ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴀᴜᴛᴏʀᴇsᴘᴏɴsᴇ <ᴛʀɪɢɢᴇʀ> | <ʀᴇᴘʟʏ>`"),
    "myinfo": ("🪪 ᴍʏɪɴꜰᴏ", "ᴀᴘɴᴇ ᴀᴄᴄᴏᴜɴᴛ ᴋɪ ᴘᴜʀɪ ᴅᴇᴛᴀɪʟs ᴀᴜʀ ʙɪᴏ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴍʏɪɴꜰᴏ`"),
    "setname": ("✏️ sᴇᴛɴᴀᴍᴇ", "ᴀᴘɴᴀ ᴘʀᴏꜰɪʟᴇ ꜰɪʀsᴛ ɴᴀᴍᴇ ᴄʜᴀɴɢᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.sᴇᴛɴᴀᴍᴇ <ɴᴀᴍᴇ>`"),
    "setbio": ("📝 sᴇᴛʙɪᴏ", "ᴀᴘɴᴀ ᴘʀᴏꜰɪʟᴇ ʙɪᴏ ᴜᴘᴅᴀᴛᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.sᴇᴛʙɪᴏ <ʙɪᴏ>`"),
    "setpic": ("🖼️ sᴇᴛᴘɪᴄ", "ʀᴇᴘʟɪᴇᴅ ᴘʜᴏᴛᴏ ᴋᴏ ᴘʀᴏꜰɪʟᴇ ᴘɪᴄ sᴇᴛ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** ᴘʜᴏᴛᴏ ᴘᴀʀ ʀᴇᴘʟʏ + `.sᴇᴛᴘɪᴄ`"),
    "delpic": ("🗑️ ᴅᴇʟᴘɪᴄ", "ᴄᴜʀʀᴇɴᴛ ᴘʀᴏꜰɪʟᴇ ᴘʜᴏᴛᴏ ᴅᴇʟᴇᴛᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴅᴇʟᴘɪᴄ`"),
    "username": ("🏷️ ᴜsᴇʀɴᴀᴍᴇ", "ᴀᴘɴᴀ ᴘᴜʙʟɪᴄ ᴜsᴇʀɴᴀᴍᴇ ᴄʜᴀɴɢᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴜsᴇʀɴᴀᴍᴇ <ɴᴇᴡ_ᴜsᴇʀɴᴀᴍᴇ>`"),
    "info": ("ℹ️ ɪɴꜰᴏ", "ᴜsᴇʀ ᴋɪ ʙᴀsɪᴄ ᴀᴄᴄᴏᴜɴᴛ ɪɴꜰᴏ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ɪɴꜰᴏ [@ᴜsᴇʀɴᴀᴍᴇ/ɪᴅ/ʀᴇᴘʟʏ]`"),
    "clone": ("🧬 ᴄʟᴏɴᴇ", "ᴋɪsɪ ᴜsᴇʀ ᴋɪ ᴘʀᴏꜰɪʟᴇ ᴄʟᴏɴᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** ᴜsᴇʀ ᴋᴇ ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + `.ᴄʟᴏɴᴇ`"),
    "restclone": ("♻️ ʀᴇsᴛᴄʟᴏɴᴇ", "ᴄʟᴏɴᴇ ᴋᴀʀɴᴇ sᴇ ᴘᴇʜʟᴇ ᴋɪ ᴘʀᴏꜰɪʟᴇ ᴡᴀᴘᴀs ʟᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ʀᴇsᴛᴄʟᴏɴᴇ`"),
    "premiumon": ("💎 ᴘʀᴇᴍɪᴜᴍᴏɴ", "ᴘʀᴇᴍɪᴜᴍ ᴘʀᴇꜰᴇʀᴇɴᴄᴇ ᴍᴏᴅᴇ ᴏɴ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴘʀᴇᴍɪᴜᴍᴏɴ`"),
    "premiumoff": ("⚪ ᴘʀᴇᴍɪᴜᴍᴏꜰꜰ", "ᴘʀᴇᴍɪᴜᴍ ᴘʀᴇꜰᴇʀᴇɴᴄᴇ ᴍᴏᴅᴇ ᴏꜰꜰ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴘʀᴇᴍɪᴜᴍᴏꜰꜰ`"),
    "block": ("🔨 ʙʟᴏᴄᴋ", "ᴋɪsɪ ᴜsᴇʀ ᴋᴏ ʙʟᴏᴄᴋ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ʙʟᴏᴄᴋ <ᴜsᴇʀ_ɪᴅ>` ʏᴀ ʀᴇᴘʟʏ"),
    "unblock": ("🔓 ᴜɴʙʟᴏᴄᴋ", "ʙʟᴏᴄᴋᴇᴅ ᴜsᴇʀ ᴋᴏ ᴜɴʙʟᴏᴄᴋ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴜɴʙʟᴏᴄᴋ <ᴜsᴇʀ_ɪᴅ>` ʏᴀ ʀᴇᴘʟʏ"),
    "blocked": ("📃 ʙʟᴏᴄᴋᴇᴅ", "ʙʟᴏᴄᴋᴇᴅ ᴜsᴇʀs ᴋɪ ʟɪsᴛ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ʙʟᴏᴄᴋᴇᴅ`"),
    "clearblocked": ("🧹 ᴄʟᴇᴀʀʙʟᴏᴄᴋᴇᴅ", "sᴀʙʜɪ ʙʟᴏᴄᴋᴇᴅ ᴜsᴇʀs ᴋᴏ ᴜɴʙʟᴏᴄᴋ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴄʟᴇᴀʀʙʟᴏᴄᴋᴇᴅ`"),
    "sessions": ("📱 sᴇssɪᴏɴs", "ᴀᴄᴛɪᴠᴇ ʟᴏɢɪɴ ᴅᴇᴠɪᴄᴇs ᴀᴜʀ sᴇssɪᴏɴs ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.sᴇssɪᴏɴs`"),
    "privacy": ("🕵️ ᴘʀɪᴠᴀᴄʏ", "ᴘʀɪᴠᴀᴄʏ ᴀᴜʀ ᴅᴍ ᴘʀᴏᴛᴇᴄᴛɪᴏɴ sᴛᴀᴛᴜs ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴘʀɪᴠᴀᴄʏ`"),
    "dmprivacyon": ("🛡️ ᴅᴍᴘʀɪᴠᴀᴄʏᴏɴ", "ᴅᴍ ᴘʀɪᴠᴀᴄʏ ᴘʀᴏᴛᴇᴄᴛɪᴏɴ ᴏɴ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴅᴍᴘʀɪᴠᴀᴄʏᴏɴ`"),
    "dmprivacyoff": ("🔓 ᴅᴍᴘʀɪᴠᴀᴄʏᴏꜰꜰ", "ᴅᴍ ᴘʀɪᴠᴀᴄʏ ᴘʀᴏᴛᴇᴄᴛɪᴏɴ ᴏꜰꜰ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴅᴍᴘʀɪᴠᴀᴄʏᴏꜰꜰ`"),
    "dmapprove": ("✅ ᴅᴍᴀᴘᴘʀᴏᴠᴇ", "ᴜsᴇʀ ᴋᴏ ᴅᴍ ᴋᴇ ʟɪʏᴇ ᴀᴘᴘʀᴏᴠᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴅᴍᴀᴘᴘʀᴏᴠᴇ`"),
    "dmunapprove": ("❌ ᴅᴍᴜɴᴀᴘᴘʀᴏᴠᴇ", "ᴜsᴇʀ ᴋᴏ ᴅᴍ ʟɪsᴛ sᴇ ʜᴀᴛᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴅᴍᴜɴᴀᴘᴘʀᴏᴠᴇ`"),
    "save": ("💾 sᴀᴠᴇ", "ʀᴇᴘʟɪᴇᴅ ᴍᴇssᴀɢᴇ ᴋᴏ sᴀᴠᴇᴅ ᴍᴇssᴀɢᴇs ᴍᴇɪɴ ʙʜᴇᴊᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + `.sᴀᴠᴇ`"),
    "del": ("🧽 ᴅᴇʟ", "ʀᴇᴘʟɪᴇᴅ ᴍᴇssᴀɢᴇ ᴀᴜʀ ᴄᴏᴍᴍᴀɴᴅ ᴅᴇʟᴇᴛᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + `.ᴅᴇʟ`"),
    "edit": ("✍️ ᴇᴅɪᴛ", "ᴀᴘɴᴇ ᴘᴜʀᴀɴᴇ ᴍᴇssᴀɢᴇ ᴋᴏ ᴇᴅɪᴛ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + `.ᴇᴅɪᴛ <ɴᴇᴡ ᴛᴇxᴛ>`"),
    "pin": ("📌 ᴘɪɴ", "ʀᴇᴘʟɪᴇᴅ ᴍᴇssᴀɢᴇ ᴋᴏ ᴄʜᴀᴛ ᴍᴇɪɴ ᴘɪɴ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + `.ᴘɪɴ`"),
    "unpin": ("📍 ᴜɴᴘɪɴ", "ᴘɪɴɴᴇᴅ ᴍᴇssᴀɢᴇ ᴋᴏ ᴜɴᴘɪɴ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴜɴᴘɪɴ`"),
    "purge": ("🔥 ᴘᴜʀɢᴇ", "ʀᴇᴘʟɪᴇᴅ ᴍᴇssᴀɢᴇ sᴇ ᴄᴜʀʀᴇɴᴛ ᴛᴀᴋ ᴍᴇssᴀɢᴇs ᴅᴇʟᴇᴛᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + `.ᴘᴜʀɢᴇ`"),
    "tagall": ("📣 ᴛᴀɢᴀʟʟ", "ɢʀᴏᴜᴘ ᴍᴇᴍʙᴇʀs ᴋᴏ ʙᴀᴛᴄʜ ᴍᴇɪɴ ᴛᴀɢ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴛᴀɢᴀʟʟ [ᴍᴇssᴀɢᴇ]`"),
    "onetag": ("🎯 ᴏɴᴇᴛᴀɢ", "ᴇᴋ-ᴇᴋ ᴋᴀʀᴋᴇ ᴍᴇᴍʙᴇʀs ᴋᴏ ᴛᴀɢ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴏɴᴇᴛᴀɢ [ᴍᴇssᴀɢᴇ]`"),
    "vcloggeron": ("🎙️ ᴠᴄʟᴏɢɢᴇʀᴏɴ", "ᴠᴏɪᴄᴇ ᴄʜᴀᴛ ᴊᴏɪɴ/ʟᴇᴀᴠᴇ ʟᴏɢɢɪɴɢ ᴏɴ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴠᴄʟᴏɢɢᴇʀᴏɴ`"),
    "vcloggeroff": ("🔇 ᴠᴄʟᴏɢɢᴇʀᴏꜰꜰ", "ᴠᴏɪᴄᴇ ᴄʜᴀᴛ ʟᴏɢɢɪɴɢ ᴏꜰꜰ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴠᴄʟᴏɢɢᴇʀᴏꜰꜰ`"),
    "stop": ("🛑 sᴛᴏᴘ", "ᴄʜᴀʟ ʀᴀʜɪ ᴛᴀɢɢɪɴɢ ᴘʀᴏᴄᴇss ʀᴏᴋᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.sᴛᴏᴘ`"),
    "font": ("🔡 ꜰᴏɴᴛ", "ᴛᴇxᴛ ᴋᴏ sᴛʏʟɪsʜ sᴍᴀʟʟ ᴄᴀᴘs ꜰᴏɴᴛ ᴍᴇɪɴ ʙᴀᴅᴀʟᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ꜰᴏɴᴛ <ᴛᴇxᴛ>`"),
    "afk": ("🌙 ᴀꜰᴋ", "ᴀꜰᴋ ᴍᴏᴅᴇ ᴏɴ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴀꜰᴋ [ʀᴇᴀsᴏɴ]`"),
    "calc": ("🧮 ᴄᴀʟᴄ", "ᴍᴀᴛʜ ᴄᴀʟᴄᴜʟᴀᴛɪᴏɴ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴄᴀʟᴄ 10 + 20 * 2`"),
    "time": ("⏰ ᴛɪᴍᴇ", "ᴄᴜʀʀᴇɴᴛ ᴅᴀᴛᴇ & ᴛɪᴍᴇ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴛɪᴍᴇ`"),
    "weather": ("⛅ ᴡᴇᴀᴛʜᴇʀ", "ᴄɪᴛʏ ᴋᴀ ᴡᴇᴀᴛʜᴇʀ sᴛᴀᴛᴜs ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴡᴇᴀᴛʜᴇʀ <ᴄɪᴛʏ>`"),
    "id": ("🔢 ɪᴅ", "ᴄʜᴀᴛ, ᴜsᴇʀ ᴀᴜʀ ʀᴇᴘʟʏ ɪᴅ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ɪᴅ`"),
    "json": ("🧩 ᴊsᴏɴ", "ᴍᴇssᴀɢᴇ ᴋᴀ ʀᴀᴡ ᴊsᴏɴ ᴅᴀᴛᴀ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + `.ᴊsᴏɴ`"),
    "ping": ("⚡ ᴘɪɴɢ", "ᴜsᴇʀʙᴏᴛ ʀᴇsᴘᴏɴsᴇ sᴘᴇᴇᴅ (ᴍs) ᴄʜᴇᴄᴋ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴘɪɴɢ`"),
    "alive": ("💚 ᴀʟɪᴠᴇ", "ᴜsᴇʀʙᴏᴛ ᴀʟɪᴠᴇ sᴛᴀᴛᴜs ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴀʟɪᴠᴇ`"),
    "autoreply": ("💬 ᴀᴜᴛᴏʀᴇᴘʟʏ", "ᴄᴜsᴛᴏᴍ ᴀᴜᴛᴏ-ʀᴇᴘʟʏ ᴛʀɪɢɢᴇʀ sᴇᴛ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴀᴜᴛᴏʀᴇᴘʟʏ <ᴛʀɪɢɢᴇʀ> | <ʀᴇᴘʟʏ>`"),
    "autoseen": ("👀 ᴀᴜᴛᴏsᴇᴇɴ", "ᴀᴜᴛᴏ-sᴇᴇɴ ᴍᴏᴅᴇ ᴛᴏɢɢʟᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴀᴜᴛᴏsᴇᴇɴ`"),
    "nightmode": ("🌃 ɴɪɢʜᴛᴍᴏᴅᴇ", "ɴɪɢʜᴛ ᴍᴏᴅᴇ ᴛᴏɢɢʟᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ɴɪɢʜᴛᴍᴏᴅᴇ`"),
    "gcast": ("📢 ɢᴄᴀsᴛ", "ɢʀᴏᴜᴘs ᴍᴇɪɴ ʙʀᴏᴀᴅᴄᴀsᴛ ᴍᴇssᴀɢᴇ ʙʜᴇᴊᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ɢᴄᴀsᴛ <ᴍᴇssᴀɢᴇ>`"),
    "backup": ("🗄️ ʙᴀᴄᴋᴜᴘ", "ᴍᴏɴɢᴏᴅʙ ᴍᴇɪɴ sᴀᴠᴇᴅ ᴀᴄᴄᴏᴜɴᴛs ᴄᴏᴜɴᴛ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ʙᴀᴄᴋᴜᴘ`"),
    "restart": ("🔄 ʀᴇsᴛᴀʀᴛ", "ᴜsᴇʀʙᴏᴛ ʀᴇʟᴏᴀᴅ/ʀᴇsᴛᴀʀᴛ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ʀᴇsᴛᴀʀᴛ`"),
}


def q_wrap(text: str) -> str:
    return f"<blockquote>{text}</blockquote>"


def fsub_text() -> str:
    return q_wrap(
        "「 **ꜰᴏʀᴄᴇ sᴜʙsᴄʀɪʙᴇ ʀᴇǫᴜɪʀᴇᴅ** »\n\n"
        "✦ ʙᴏᴛ ᴜsᴇ ᴋᴀʀɴᴇ ᴋᴇ ʟɪʏᴇ ɴɪᴄʜᴇ ᴅɪʏᴇ ɢᴀʏᴇ ᴛɪɴᴏ ᴄʜᴀɴɴᴇʟs ᴊᴏɪɴ ᴋᴀʀᴇɪɴ:\n"
        "• `https://t.me/Novas_Store`\n"
        "• `https://t.me/Nova_coder`\n"
        "• `https://t.me/NovaBot_Update`\n\n"
        "✦ ᴊᴏɪɴ ᴋᴀʀɴᴇ ᴋᴇ ʙᴀᴀᴅ `✅ ᴊᴏɪɴᴇᴅ` ᴘᴀʀ ᴄʟɪᴄᴋ ᴋᴀʀᴇɪɴ."
    )


def fsub_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [btn("🛒 ɴᴏᴠᴀs sᴛᴏʀᴇ", url="https://t.me/Novas_Store", style="primary")],
        [btn("💻 ɴᴏᴠᴀ ᴄᴏᴅᴇʀ", url="https://t.me/Nova_coder", style="primary")],
        [btn("📢 ɴᴏᴠᴀʙᴏᴛ ᴜᴘᴅᴀᴛᴇ", url="https://t.me/NovaBot_Update", style="primary")],
        [btn("✅ ᴊᴏɪɴᴇᴅ", callback_data="fsub_verify", style="success")],
    ])


def broadcast_footer_keyboard() -> InlineKeyboardMarkup:
    owner_url = f"https://t.me/{config.OWNER_USERNAME.lstrip('@')}"
    row = [btn("👑 Owner", url=owner_url, style="danger")]
    if getattr(config, "UPDATE_LINK", ""):
        row.append(btn("📢 Updates", url=config.UPDATE_LINK, style="primary"))
    if getattr(config, "SUPPORT_LINK", ""):
        row.append(btn("❓ Help", url=config.SUPPORT_LINK, style="success"))
    return InlineKeyboardMarkup([row])


def start_caption() -> str:
    return q_wrap(
        "「 **ᴡᴇʟᴄᴏᴍᴇ ᴛᴏ ɴᴏᴠᴀ ᴜsᴇʀʙᴏᴛ ᴍᴀɴᴀɢᴇʀ** »\n\n"
        "✦ **sᴛᴀʀᴛ:** ᴀᴄᴛɪᴠᴇ & ʀᴇᴀᴅʏ\n"
        f"✦ **ᴏᴡɴᴇʀ:** `{config.OWNER_USERNAME}`\n"
        "✦ **ᴄᴏᴍᴍᴀɴᴅs:** 70 ᴜsᴇʀʙᴏᴛ ᴄᴏᴍᴍᴀɴᴅs\n"
        "✦ **ᴍᴜʟᴛɪ-ᴀᴄᴄᴏᴜɴᴛ:** ᴘᴀɢɪɴᴀᴛᴇᴅ sᴜᴘᴘᴏʀᴛ\n\n"
        "_ɴɪᴄʜᴇ ᴅɪʏᴇ ɢᴀʏᴇ ʙᴜᴛᴛᴏɴs sᴇ ᴀᴄᴄᴏᴜɴᴛ, ʜᴇʟᴘ & ᴄᴏᴍᴍᴀɴᴅ, ᴜᴘᴅᴀᴛᴇ/sᴜᴘᴘᴏʀᴛ ᴀᴜʀ ɢᴜɪᴅᴇ ᴏᴘᴇɴ ᴋᴀʀᴇɪɴ._"
    )


def guide_text() -> str:
    return q_wrap(
        "「 **ᴀ ᴛᴏ ᴢ ʙᴏᴛ & ᴜsᴇʀʙᴏᴛ ɢᴜɪᴅᴇ** »\n\n"
        "**🤖 ʙᴏᴛ ᴄᴏᴍᴍᴀɴᴅs:**\n"
        "• `/start` — ᴍᴀɪɴ ᴘᴀɴᴇʟ\n"
        "• `/account_list` — sᴀᴠᴇᴅ ᴀᴄᴄᴏᴜɴᴛs\n"
        "• `/add_account` — sᴛʀɪɴɢ sᴇssɪᴏɴ ᴘᴀsᴛᴇ ᴋᴀʀᴋᴇ ᴀᴄᴛɪᴠᴇ ᴋᴀʀᴇɪɴ\n"
        "• `/broadcast` — ʀᴇᴘʟʏ ᴄʜᴀɴɴᴇʟ/ᴍᴇᴅɪᴀ/ᴛᴇxᴛ ᴛᴏ ʙʀᴏᴀᴅᴄᴀsᴛ\n"
        "• `/update_all` — (ᴏᴡɴᴇʀ) sᴀʙʜɪ ᴀᴄᴄᴏᴜɴᴛs ʀᴇʟᴏᴀᴅ ᴋᴀʀᴇɪɴ\n"
        "• `/remove_all_account` — (ᴏᴡɴᴇʀ) sᴀʙʜɪ ᴀᴄᴄᴏᴜɴᴛs ʀᴇᴍᴏᴠᴇ ᴋᴀʀᴇɪɴ"
    )


def userbot_full_help_text() -> str:
    return q_wrap(
        "「 **ᴜsᴇʀʙᴏᴛ ʜᴇʟᴘ & ᴄᴏᴍᴍᴀɴᴅs (70)** »\n\n"
        "✦ **ᴛᴀɢɢɪɴɢ:** `.tagall` `.onetag` `.stop`\n"
        "✦ **ᴘʀᴏꜰɪʟᴇ:** `.profile` `.whois` `.stalk` `.myinfo` `.setname` `.setbio` `.setpic` `.delpic` `.clone` `.restclone`\n"
        "✦ **sᴇᴄᴜʀɪᴛʏ:** `.security` `.2fa` `.sessioncheck` `.loginalert` `.antispam` `.antiforward` `.block` `.unblock` `.dmprivacyon` `.dmprivacyoff`\n"
        "✦ **ᴄʜᴀᴛ/ᴜᴛɪʟ:** `.save` `.del` `.edit` `.pin` `.unpin` `.purge` `.qr` `.translate` `.calc` `.ping` `.alive` `.gcast`"
    )


def start_keyboard() -> InlineKeyboardMarkup:
    owner_url = f"https://t.me/{config.OWNER_USERNAME.lstrip('@')}"
    return InlineKeyboardMarkup([
        [
            btn("➕ ᴀᴅᴅ ᴀᴄᴄᴏᴜɴᴛ", callback_data="add_account_start", style="success"),
            btn("👑 Owner", url=owner_url, style="danger"),
        ],
        [
            btn("📖 ʜᴇʟᴘ & ᴄᴏᴍᴍᴀɴᴅ", callback_data="open_help_p0", style="primary"),
        ],
        [
            btn("📢 Updates", url=config.UPDATE_LINK, style="primary"),
            btn("❓ Help", url=config.SUPPORT_LINK, style="success"),
        ],
        [
            btn("👑 Owner", url=owner_url, style="danger"),
            btn("📘 ɢᴜɪᴅᴇ", callback_data="open_guide", style="primary"),
        ],
    ])


def help_keyboard(page: int = 0) -> InlineKeyboardMarkup:
    items = list(COMMAND_GUIDES.items())
    per_page = 6
    total_pages = max(1, math.ceil(len(items) / per_page))
    page = max(0, min(page, total_pages - 1))
    chunk = items[page * per_page : (page + 1) * per_page]

    rows = []
    for i in range(0, len(chunk), 3):
        row = [
            btn(label, callback_data=f"guide_{key}_{page}", style="primary")
            for key, (label, _) in chunk[i : i + 3]
        ]
        rows.append(row)

    nav_row = []
    if page > 0:
        nav_row.append(btn("⬅️ ʙᴀᴄᴋ", callback_data=f"open_help_p{page - 1}", style="primary"))
    nav_row.append(btn("🏠 ᴍᴇɴᴜ", callback_data="back_start", style="danger"))
    if page < total_pages - 1:
        nav_row.append(btn("➡️ ɴᴇxᴛ", callback_data=f"open_help_p{page + 1}", style="primary"))
    rows.append(nav_row)

    return InlineKeyboardMarkup(rows)


async def build_accounts_page(page: int):
    all_accs = await get_all_accounts()
    per_page = 6
    total = len(all_accs)

    if total == 0:
        text = q_wrap(
            "「 **ᴀᴄᴄᴏᴜɴᴛs ʟɪsᴛ** »\n\n"
            "✦ ᴅᴀᴛᴀʙᴀsᴇ ᴍᴇɪɴ ᴀʙʜɪ ᴋᴏɪ ᴀᴄᴄᴏᴜɴᴛ ɴᴀʜɪ ʜᴀɪ.\n"
            "✦ ɴᴇᴡ ᴀᴄᴄᴏᴜɴᴛ ᴊᴏᴅɴᴇ ᴋᴇ ʟɪʏᴇ `➕ ᴀᴅᴅ ᴀᴄᴄᴏᴜɴᴛ` ᴅᴀʙᴀᴇɪɴ."
        )
        kb = InlineKeyboardMarkup([[btn("🏠 ᴍᴇɴᴜ", callback_data="back_start", style="danger")]])
        return text, kb

    total_pages = max(1, math.ceil(total / per_page))
    page = max(0, min(page, total_pages - 1))
    chunk = all_accs[page * per_page : (page + 1) * per_page]

    lines = [f"「 **ᴀᴄᴄᴏᴜɴᴛs ʟɪsᴛ (ᴘᴀɢᴇ {page + 1}/{total_pages})** »\n"]
    buttons = []

    for i in range(0, len(chunk), 3):
        row = []
        for offset, acc in enumerate(chunk[i : i + 3]):
            actual_idx = page * per_page + i + offset
            name = acc.get("name") or "Unknown"
            lines.append(f"✦ **{actual_idx + 1}.** `{name}`")
            row.append(btn(f"👤 {name}", callback_data=f"acc_detail_{actual_idx}", style="primary"))
        buttons.append(row)

    nav_row = []
    if page > 0:
        nav_row.append(btn("⬅️ ʙᴀᴄᴋ", callback_data=f"acc_page_{page - 1}", style="primary"))
    nav_row.append(btn("🏠 ᴍᴇɴᴜ", callback_data="back_start", style="danger"))
    if page < total_pages - 1:
        nav_row.append(btn("➡️ ɴᴇxᴛ", callback_data=f"acc_page_{page + 1}", style="primary"))
    buttons.append(nav_row)

    return q_wrap("\n".join(lines)), InlineKeyboardMarkup(buttons)
