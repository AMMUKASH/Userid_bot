import math
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup
import config
from database import get_all_accounts

COMMAND_GUIDES = {
    # --- 1. USER & UTILITY (10) ---
    "profile": ("👤 .ᴘʀᴏꜰɪʟᴇ", "ᴄᴏᴍᴘʟᴇᴛᴇ ᴘʀᴏꜰɪʟᴇ ᴏᴠᴇʀᴠɪᴇᴡ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴘʀᴏꜰɪʟᴇ`"),
    "whois": ("🔍 .ᴡʜᴏɪs", "ᴜsᴇʀ ᴋɪ ᴅᴇᴛᴀɪʟᴇᴅ ᴘᴜʙʟɪᴄ ɪɴꜰᴏ ɴɪᴋᴀʟᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴡʜᴏɪs [@ᴜsᴇʀɴᴀᴍᴇ / ɪᴅ / ʀᴇᴘʟʏ]`"),
    "stalk": ("👁️ .sᴛᴀʟᴋ", "ᴘᴜʙʟɪᴄ ᴘʀᴏꜰɪʟᴇ ᴄʜᴀɴɢᴇs & ᴅᴄ/sᴛᴀᴛᴜs sᴜᴍᴍᴀʀʏ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.sᴛᴀʟᴋ [@ᴜsᴇʀɴᴀᴍᴇ / ʀᴇᴘʟʏ]`"),
    "history": ("🕒 .ʜɪsᴛᴏʀʏ", "ʀᴇᴄᴇɴᴛ ᴄʜᴀᴛ ᴀᴄᴛɪᴠɪᴛʏ sᴜᴍᴍᴀʀʏ ᴅᴇᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ʜɪsᴛᴏʀʏ [ʟɪᴍɪᴛ]`"),
    "afkstats": ("💤 .ᴀꜰᴋsᴛᴀᴛs", "ᴀꜰᴋ sᴛᴀᴛɪsᴛɪᴄs ᴀᴜʀ ᴍᴇɴᴛɪᴏɴ ᴄᴏᴜɴᴛ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴀꜰᴋsᴛᴀᴛs`"),
    "myid": ("🆔 .ᴍʏɪᴅ", "ᴀᴄᴄᴏᴜɴᴛ, ᴄʜᴀᴛ ᴀᴜʀ ʀᴇᴘʟɪᴇᴅ ᴜsᴇʀ ɪᴅ ᴅᴇᴛᴀɪʟs ᴅᴇᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴍʏɪᴅ`"),
    "emojify": ("✨ .ᴇᴍᴏᴊɪꜰʏ", "ᴛᴇxᴛ ᴋᴏ sᴛʏʟɪsʜ ᴇᴍᴏᴊɪ ᴛᴇxᴛ ᴍᴇɪɴ ᴄᴏɴᴠᴇʀᴛ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴇᴍᴏᴊɪꜰʏ <ᴛᴇxᴛ>`"),
    "fontlist": ("🔤 .ꜰᴏɴᴛʟɪsᴛ", "ᴀᴠᴀɪʟᴀʙʟᴇ ꜰᴏɴᴛs ʟɪsᴛ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ꜰᴏɴᴛʟɪsᴛ [ᴛᴇxᴛ]`"),
    "qr": ("📱 .ǫʀ", "ᴛᴇxᴛ ʏᴀ ʟɪɴᴋ ᴋᴀ ǫʀ ᴄᴏᴅᴇ ɪᴍᴀɢᴇ ʙᴀɴᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ǫʀ <ᴛᴇxᴛ/ʟɪɴᴋ>`"),
    "translate": ("🌐 .ᴛʀᴀɴsʟᴀᴛᴇ", "ᴍᴇssᴀɢᴇ ᴋᴏ ᴅᴜsʀɪ ʟᴀɴɢᴜᴀɢᴇ ᴍᴇɪɴ ᴛʀᴀɴsʟᴀᴛᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴛʀᴀɴsʟᴀᴛᴇ <ʟᴀɴɢ> <ᴛᴇxᴛ>`"),

    # --- 2. SECURITY & PROTECTION (9) ---
    "security": ("🛡️ .sᴇᴄᴜʀɪᴛʏ", "ᴀᴄᴄᴏᴜɴᴛ sᴇᴄᴜʀɪᴛʏ ᴏᴠᴇʀᴠɪᴇᴡ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.sᴇᴄᴜʀɪᴛʏ`"),
    "2fa": ("🔐 .2ꜰᴀ", "ᴛᴡᴏ-sᴛᴇᴘ ᴠᴇʀɪꜰɪᴄᴀᴛɪᴏɴ sᴛᴀᴛᴜs ᴄʜᴇᴄᴋ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.2ꜰᴀ`"),
    "sessioncheck": ("💻 .sᴇssɪᴏɴᴄʜᴇᴄᴋ", "ᴀᴄᴛɪᴠᴇ sᴇssɪᴏɴs & ᴅᴇᴠɪᴄᴇs ᴄʜᴇᴄᴋ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.sᴇssɪᴏɴᴄʜᴇᴄᴋ`"),
    "loginalert": ("🚨 .ʟᴏɢɪɴᴀʟᴇʀᴛ", "ɴᴇᴡ ʟᴏɢɪɴ ɴᴏᴛɪꜰɪᴄᴀᴛɪᴏɴ ᴏɴ/ᴏꜰꜰ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ʟᴏɢɪɴᴀʟᴇʀᴛ [ᴏɴ/ᴏꜰꜰ]`"),
    "antispam": ("🚫 .ᴀɴᴛɪsᴘᴀᴍ", "ɪɴᴄᴏᴍɪɴɢ sᴘᴀᴍ ꜰɪʟᴛᴇʀ ᴄᴏɴᴛʀᴏʟ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴀɴᴛɪsᴘᴀᴍ [ᴏɴ/ᴏꜰꜰ]`"),
    "antiforward": ("↪️ .ᴀɴᴛɪꜰᴏʀᴡᴀʀᴅ", "ꜰᴏʀᴡᴀʀᴅᴇᴅ ᴍᴇssᴀɢᴇs ꜰɪʟᴛᴇʀ ᴄᴏɴᴛʀᴏʟ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴀɴᴛɪꜰᴏʀᴡᴀʀᴅ [ᴏɴ/ᴏꜰꜰ]`"),
    "blocklist": ("⛔ .ʙʟᴏᴄᴋʟɪsᴛ", "ʙʟᴏᴄᴋᴇᴅ ᴜsᴇʀs ᴍᴀɴᴀɢᴇᴍᴇɴᴛ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ʙʟᴏᴄᴋʟɪsᴛ`"),
    "safemode": ("🛟 .sᴀꜰᴇᴍᴏᴅᴇ", "sᴀꜰᴇ ᴀᴜᴛᴏᴍᴀᴛɪᴏɴ ᴍᴏᴅᴇ ᴄᴏɴᴛʀᴏʟ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.sᴀꜰᴇᴍᴏᴅᴇ [ᴏɴ/ᴏꜰꜰ]`"),
    "privacycheck": ("🔒 .ᴘʀɪᴠᴀᴄʏᴄʜᴇᴄᴋ", "ᴘʀɪᴠᴀᴄʏ sᴇᴛᴛɪɴɢs ᴏᴠᴇʀᴠɪᴇᴡ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴘʀɪᴠᴀᴄʏᴄʜᴇᴄᴋ`"),

    # --- 3. SMART AUTOMATION (1) ---
    "autoresponse": ("🤖 .ᴀᴜᴛᴏʀᴇsᴘᴏɴsᴇ", "ᴄᴜsᴛᴏᴍ ᴀᴜᴛᴏ-ʀᴇᴘʟʏ ʀᴜʟᴇs ᴀᴅᴅ/ʟɪsᴛ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴀᴜᴛᴏʀᴇsᴘᴏɴsᴇ <ᴛʀɪɢɢᴇʀ> | <ʀᴇᴘʟʏ>`"),

    # --- 4. CODERNOVA: ACCOUNT & PROFILE (11) ---
    "myinfo": ("🪪 .ᴍʏɪɴꜰᴏ", "ᴀᴘɴᴇ ᴀᴄᴄᴏᴜɴᴛ ᴋɪ ᴘᴜʀɪ ᴅᴇᴛᴀɪʟs ᴀᴜʀ ʙɪᴏ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴍʏɪɴꜰᴏ`"),
    "setname": ("✏️ .sᴇᴛɴᴀᴍᴇ", "ᴀᴘɴᴀ ᴘʀᴏꜰɪʟᴇ ꜰɪʀsᴛ ɴᴀᴍᴇ ᴄʜᴀɴɢᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.sᴇᴛɴᴀᴍᴇ <ɴᴀᴍᴇ>`"),
    "setbio": ("📝 .sᴇᴛʙɪᴏ", "ᴀᴘɴᴀ ᴘʀᴏꜰɪʟᴇ ʙɪᴏ ᴜᴘᴅᴀᴛᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.sᴇᴛʙɪᴏ <ʙɪᴏ>`"),
    "setpic": ("🖼️ .sᴇᴛᴘɪᴄ", "ʀᴇᴘʟɪᴇᴅ ᴘʜᴏᴛᴏ ᴋᴏ ᴘʀᴏꜰɪʟᴇ ᴘɪᴄ sᴇᴛ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** ᴘʜᴏᴛᴏ ᴘᴀʀ ʀᴇᴘʟʏ + `.sᴇᴛᴘɪᴄ`"),
    "delpic": ("🗑️ .ᴅᴇʟᴘɪᴄ", "ᴄᴜʀʀᴇɴᴛ ᴘʀᴏꜰɪʟᴇ ᴘʜᴏᴛᴏ ᴅᴇʟᴇᴛᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴅᴇʟᴘɪᴄ`"),
    "username": ("🏷️ .ᴜsᴇʀɴᴀᴍᴇ", "ᴀᴘɴᴀ ᴘᴜʙʟɪᴄ ᴜsᴇʀɴᴀᴍᴇ ᴄʜᴀɴɢᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴜsᴇʀɴᴀᴍᴇ <ɴᴇᴡ_ᴜsᴇʀɴᴀᴍᴇ>`"),
    "info": ("ℹ️ .ɪɴꜰᴏ", "ᴜsᴇʀ ᴋɪ ʙᴀsɪᴄ ᴀᴄᴄᴏᴜɴᴛ ɪɴꜰᴏ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ɪɴꜰᴏ [@ᴜsᴇʀɴᴀᴍᴇ/ɪᴅ/ʀᴇᴘʟʏ]`"),
    "clone": ("🧬 .ᴄʟᴏɴᴇ", "ᴋɪsɪ ᴜsᴇʀ ᴋɪ ᴘʀᴏꜰɪʟᴇ ᴄʟᴏɴᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** ᴜsᴇʀ ᴋᴇ ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + `.ᴄʟᴏɴᴇ`"),
    "restclone": ("♻️ .ʀᴇsᴛᴄʟᴏɴᴇ", "ᴄʟᴏɴᴇ ᴋᴀʀɴᴇ sᴇ ᴘᴇʜʟᴇ ᴋɪ ᴘʀᴏꜰɪʟᴇ ᴡᴀᴘᴀs ʟᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ʀᴇsᴛᴄʟᴏɴᴇ`"),
    "premiumon": ("💎 .ᴘʀᴇᴍɪᴜᴍᴏɴ", "ᴘʀᴇᴍɪᴜᴍ ᴘʀᴇꜰᴇʀᴇɴᴄᴇ ᴍᴏᴅᴇ ᴏɴ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴘʀᴇᴍɪᴜᴍᴏɴ`"),
    "premiumoff": ("⚪ .ᴘʀᴇᴍɪᴜᴍᴏꜰꜰ", "ᴘʀᴇᴍɪᴜᴍ ᴘʀᴇꜰᴇʀᴇɴᴄᴇ ᴍᴏᴅᴇ ᴏꜰꜰ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴘʀᴇᴍɪᴜᴍᴏꜰꜰ`"),

    # --- 5. CODERNOVA: SECURITY & PRIVACY (10) ---
    "block": ("🔨 .ʙʟᴏᴄᴋ", "ᴋɪsɪ ᴜsᴇʀ ᴋᴏ ʙʟᴏᴄᴋ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ʙʟᴏᴄᴋ <ᴜsᴇʀ_ɪᴅ>` ʏᴀ ʀᴇᴘʟʏ"),
    "unblock": ("🔓 .ᴜɴʙʟᴏᴄᴋ", "ʙʟᴏᴄᴋᴇᴅ ᴜsᴇʀ ᴋᴏ ᴜɴʙʟᴏᴄᴋ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴜɴʙʟᴏᴄᴋ <ᴜsᴇʀ_ɪᴅ>` ʏᴀ ʀᴇᴘʟʏ"),
    "blocked": ("📃 .ʙʟᴏᴄᴋᴇᴅ", "ʙʟᴏᴄᴋᴇᴅ ᴜsᴇʀs ᴋɪ ʟɪsᴛ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ʙʟᴏᴄᴋᴇᴅ`"),
    "clearblocked": ("🧹 .ᴄʟᴇᴀʀʙʟᴏᴄᴋᴇᴅ", "sᴀʙʜɪ ʙʟᴏᴄᴋᴇᴅ ᴜsᴇʀs ᴋᴏ ᴜɴʙʟᴏᴄᴋ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴄʟᴇᴀʀʙʟᴏᴄᴋᴇᴅ`"),
    "sessions": ("📱 .sᴇssɪᴏɴs", "ᴀᴄᴛɪᴠᴇ ʟᴏɢɪɴ ᴅᴇᴠɪᴄᴇs ᴀᴜʀ sᴇssɪᴏɴs ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.sᴇssɪᴏɴs`"),
    "privacy": ("🕵️ .ᴘʀɪᴠᴀᴄʏ", "ᴘʀɪᴠᴀᴄʏ ᴀᴜʀ ᴅᴍ ᴘʀᴏᴛᴇᴄᴛɪᴏɴ sᴛᴀᴛᴜs ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴘʀɪᴠᴀᴄʏ`"),
    "dmprivacyon": ("🛡️ .ᴅᴍᴘʀɪᴠᴀᴄʏᴏɴ", "ᴅᴍ ᴘʀɪᴠᴀᴄʏ ᴘʀᴏᴛᴇᴄᴛɪᴏɴ ᴏɴ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴅᴍᴘʀɪᴠᴀᴄʏᴏɴ`"),
    "dmprivacyoff": ("🔓 .ᴅᴍᴘʀɪᴠᴀᴄʏᴏꜰꜰ", "ᴅᴍ ᴘʀɪᴠᴀᴄʏ ᴘʀᴏᴛᴇᴄᴛɪᴏɴ ᴏꜰꜰ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴅᴍᴘʀɪᴠᴀᴄʏᴏꜰꜰ`"),
    "dmapprove": ("✅ .ᴅᴍᴀᴘᴘʀᴏᴠᴇ", "ᴜsᴇʀ ᴋᴏ ᴅᴍ ᴋᴇ ʟɪʏᴇ ᴀᴘᴘʀᴏᴠᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴅᴍᴀᴘᴘʀᴏᴠᴇ`"),
    "dmunapprove": ("❌ .ᴅᴍᴜɴᴀᴘᴘʀᴏᴠᴇ", "ᴜsᴇʀ ᴋᴏ ᴅᴍ ʟɪsᴛ sᴇ ʜᴀᴛᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴅᴍᴜɴᴀᴘᴘʀᴏᴠᴇ`"),

    # --- 6. CODERNOVA: CHAT & VC MANAGEMENT (11) ---
    "save": ("💾 .sᴀᴠᴇ", "ʀᴇᴘʟɪᴇᴅ ᴍᴇssᴀɢᴇ ᴋᴏ sᴀᴠᴇᴅ ᴍᴇssᴀɢᴇs ᴍᴇɪɴ ʙʜᴇᴊᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + `.sᴀᴠᴇ`"),
    "del": ("🧽 .ᴅᴇʟ", "ʀᴇᴘʟɪᴇᴅ ᴍᴇssᴀɢᴇ ᴀᴜʀ ᴄᴏᴍᴍᴀɴᴅ ᴅᴇʟᴇᴛᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + `.ᴅᴇʟ`"),
    "edit": ("✍️ .ᴇᴅɪᴛ", "ᴀᴘɴᴇ ᴘᴜʀᴀɴᴇ ᴍᴇssᴀɢᴇ ᴋᴏ ᴇᴅɪᴛ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + `.ᴇᴅɪᴛ <ɴᴇᴡ ᴛᴇxᴛ>`"),
    "pin": ("📌 .ᴘɪɴ", "ʀᴇᴘʟɪᴇᴅ ᴍᴇssᴀɢᴇ ᴋᴏ ᴄʜᴀᴛ ᴍᴇɪɴ ᴘɪɴ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + `.ᴘɪɴ`"),
    "unpin": ("📍 .ᴜɴᴘɪɴ", "ᴘɪɴɴᴇᴅ ᴍᴇssᴀɢᴇ ᴋᴏ ᴜɴᴘɪɴ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴜɴᴘɪɴ`"),
    "purge": ("🔥 .ᴘᴜʀɢᴇ", "ʀᴇᴘʟɪᴇᴅ ᴍᴇssᴀɢᴇ sᴇ ᴄᴜʀʀᴇɴᴛ ᴛᴀᴋ ᴍᴇssᴀɢᴇs ᴅᴇʟᴇᴛᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + `.ᴘᴜʀɢᴇ`"),
    "tagall": ("📣 .ᴛᴀɢᴀʟʟ", "ɢʀᴏᴜᴘ ᴍᴇᴍʙᴇʀs ᴋᴏ ʙᴀᴛᴄʜ ᴍᴇɪɴ ᴛᴀɢ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴛᴀɢᴀʟʟ [ᴍᴇssᴀɢᴇ]`"),
    "onetag": ("🎯 .ᴏɴᴇᴛᴀɢ", "ᴇᴋ-ᴇᴋ ᴋᴀʀᴋᴇ ᴍᴇᴍʙᴇʀs ᴋᴏ ᴛᴀɢ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴏɴᴇᴛᴀɢ [ᴍᴇssᴀɢᴇ]`"),
    "vcloggeron": ("🎙️ .ᴠᴄʟᴏɢɢᴇʀᴏɴ", "ᴠᴏɪᴄᴇ ᴄʜᴀᴛ ᴊᴏɪɴ/ʟᴇᴀᴠᴇ ʟᴏɢɢɪɴɢ ᴏɴ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴠᴄʟᴏɢɢᴇʀᴏɴ`"),
    "vcloggeroff": ("🔇 .ᴠᴄʟᴏɢɢᴇʀᴏꜰꜰ", "ᴠᴏɪᴄᴇ ᴄʜᴀᴛ ʟᴏɢɢɪɴɢ ᴏꜰꜰ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴠᴄʟᴏɢɢᴇʀᴏꜰꜰ`"),
    "stop": ("🛑 .sᴛᴏᴘ", "ᴄʜᴀʟ ʀᴀʜɪ ᴛᴀɢɢɪɴɢ ᴘʀᴏᴄᴇss ʀᴏᴋᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.sᴛᴏᴘ`"),

    # --- 7. CODERNOVA: FUN & UTILITIES (9) ---
    "font": ("🔡 .ꜰᴏɴᴛ", "ᴛᴇxᴛ ᴋᴏ sᴛʏʟɪsʜ sᴍᴀʟʟ ᴄᴀᴘs ꜰᴏɴᴛ ᴍᴇɪɴ ʙᴀᴅᴀʟᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ꜰᴏɴᴛ <ᴛᴇxᴛ>`"),
    "afk": ("🌙 .ᴀꜰᴋ", "ᴀꜰᴋ ᴍᴏᴅᴇ ᴏɴ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴀꜰᴋ [ʀᴇᴀsᴏɴ]`"),
    "calc": ("🧮 .ᴄᴀʟᴄ", "ᴍᴀᴛʜ ᴄᴀʟᴄᴜʟᴀᴛɪᴏɴ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴄᴀʟᴄ 10 + 20 * 2`"),
    "time": ("⏰ .ᴛɪᴍᴇ", "ᴄᴜʀʀᴇɴᴛ ᴅᴀᴛᴇ & ᴛɪᴍᴇ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴛɪᴍᴇ`"),
    "weather": ("⛅ .ᴡᴇᴀᴛʜᴇʀ", "ᴄɪᴛʏ ᴋᴀ ᴡᴇᴀᴛʜᴇʀ sᴛᴀᴛᴜs ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴡᴇᴀᴛʜᴇʀ <ᴄɪᴛʏ>`"),
    "id": ("🔢 .ɪᴅ", "ᴄʜᴀᴛ, ᴜsᴇʀ ᴀᴜʀ ʀᴇᴘʟʏ ɪᴅ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ɪᴅ`"),
    "json": ("🧩 .ᴊsᴏɴ", "ᴍᴇssᴀɢᴇ ᴋᴀ ʀᴀᴡ ᴊsᴏɴ ᴅᴀᴛᴀ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + `.ᴊsᴏɴ`"),
    "ping": ("⚡ .ᴘɪɴɢ", "ᴜsᴇʀʙᴏᴛ ʀᴇsᴘᴏɴsᴇ sᴘᴇᴇᴅ (ᴍs) ᴄʜᴇᴄᴋ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴘɪɴɢ`"),
    "alive": ("💚 .ᴀʟɪᴠᴇ", "ᴜsᴇʀʙᴏᴛ ᴀʟɪᴠᴇ sᴛᴀᴛᴜs ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴀʟɪᴠᴇ`"),

    # --- 8. CODERNOVA: ADVANCED (6) ---
    "autoreply": ("💬 .ᴀᴜᴛᴏʀᴇᴘʟʏ", "ᴄᴜsᴛᴏᴍ ᴀᴜᴛᴏ-ʀᴇᴘʟʏ ᴛʀɪɢɢᴇʀ sᴇᴛ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴀᴜᴛᴏʀᴇᴘʟʏ <ᴛʀɪɢɢᴇʀ> | <ʀᴇᴘʟʏ>`"),
    "autoseen": ("👀 .ᴀᴜᴛᴏsᴇᴇɴ", "ᴀᴜᴛᴏ-sᴇᴇɴ ᴍᴏᴅᴇ ᴛᴏɢɢʟᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴀᴜᴛᴏsᴇᴇɴ`"),
    "nightmode": ("🌃 .ɴɪɢʜᴛᴍᴏᴅᴇ", "ɴɪɢʜᴛ ᴍᴏᴅᴇ ᴛᴏɢɢʟᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ɴɪɢʜᴛᴍᴏᴅᴇ`"),
    "gcast": ("📢 .ɢᴄᴀsᴛ", "ɢʀᴏᴜᴘs ᴍᴇɪɴ ʙʀᴏᴀᴅᴄᴀsᴛ ᴍᴇssᴀɢᴇ ʙʜᴇᴊᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ɢᴄᴀsᴛ <ᴍᴇssᴀɢᴇ>`"),
    "backup": ("🗄️ .ʙᴀᴄᴋᴜᴘ", "ᴍᴏɴɢᴏᴅʙ ᴍᴇɪɴ sᴀᴠᴇᴅ ᴀᴄᴄᴏᴜɴᴛs ᴄᴏᴜɴᴛ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ʙᴀᴄᴋᴜᴘ`"),
    "restart": ("🔄 .ʀᴇsᴛᴀʀᴛ", "ᴜsᴇʀʙᴏᴛ ʀᴇʟᴏᴀᴅ/ʀᴇsᴛᴀʀᴛ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ʀᴇsᴛᴀʀᴛ`"),
}


def q_wrap(text: str) -> str:
    return f"<blockquote>{text}</blockquote>"


def start_caption() -> str:
    return q_wrap(
        "「 **ᴡᴇʟᴄᴏᴍᴇ ᴛᴏ ɴᴏᴠᴀ ᴜsᴇʀʙᴏᴛ ᴍᴀɴᴀɢᴇʀ** »\n\n"
        "✦ **sᴛᴀʀᴛ:** ᴀᴄᴛɪᴠᴇ & ʀᴇᴀᴅʏ\n"
        f"✦ **ᴏᴡɴᴇʀ:** `{config.OWNER_USERNAME}`\n"
        "✦ **ᴄᴏᴍᴍᴀɴᴅs:** 70 ᴜsᴇʀʙᴏᴛ ᴄᴏᴍᴍᴀɴᴅs\n"
        "✦ **ᴍᴜʟᴛɪ-ᴀᴄᴄᴏᴜɴᴛ:** ᴘᴀɢɪɴᴀᴛᴇᴅ sᴜᴘᴘᴏʀᴛ (5/ᴘᴀɢᴇ)\n\n"
        "_ɴɪᴄʜᴇ ᴅɪʏᴇ ɢᴀʏᴇ ʙᴜᴛᴛᴏɴs sᴇ ᴍᴇɴᴜ, ᴀssɪsᴛᴀɴᴛ ɢᴜɪᴅᴇ, ᴜᴘᴅᴀᴛᴇ/sᴜᴘᴘᴏʀᴛ ᴀᴜʀ ᴀᴄᴄᴏᴜɴᴛs ᴏᴘᴇɴ ᴋᴀʀᴇɪɴ._"
    )


def assist_help_text() -> str:
    return q_wrap(
        "「 **ᴀssɪsᴛᴀɴᴛ ʜᴇʟᴘ ᴍᴇɴᴜ** »\n\n"
        "✦ `/sᴛᴀʀᴛ` ʏᴀ `sᴛᴀʀᴛ` — ʙᴏᴛ ᴍᴀɪɴ ᴘᴀɴᴇʟ ᴋʜᴏʟᴇɪɴ\n"
        "✦ `/ʜᴇʟᴘ` ʏᴀ `ʜᴇʟᴘ` — ᴀssɪsᴛᴀɴᴛ ʜᴇʟᴘ ᴍᴇɴᴜ (ǫᴜᴏᴛᴇs ᴍᴇɪɴ)\n"
        "✦ `/ᴀᴄᴄᴏᴜɴᴛ_ʟɪsᴛ` — ᴀᴄᴄᴏᴜɴᴛs ʟɪsᴛ (5 ᴘᴇʀ ᴘᴀɢᴇ + ɴᴇxᴛ/ᴘʀᴇᴠ)\n"
        "✦ `➕ ᴀᴅᴅ ᴀᴄᴄᴏᴜɴᴛ` — ɴᴜᴍʙᴇʀ, ᴏᴛᴘ, 2ꜰᴀ & sᴇssɪᴏɴ\n"
        "✦ `ᴜᴘᴅᴀᴛᴇ & sᴜᴘᴘᴏʀᴛ` — ɴᴏᴠᴀʙᴏᴛ_ᴜᴘᴅᴀᴛᴇ & sᴜᴘᴘᴏʀᴛ ɢʀᴏᴜᴘ"
    )


def start_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📖 ʜᴇʟᴘ ᴍᴇɴᴜ", callback_data="open_help")],
        [InlineKeyboardButton("🤖 ᴀssɪsᴛᴀɴᴛ ʜᴇʟᴘ ᴍᴇɴᴜ", callback_data="open_assist_help")],
        [InlineKeyboardButton("➕ ᴀᴅᴅ ᴀᴄᴄᴏᴜɴᴛ", callback_data="add_account_start")],
        [InlineKeyboardButton("📋 /ᴀᴄᴄᴏᴜɴᴛ_ʟɪsᴛ", callback_data="acc_page_0")],
        [InlineKeyboardButton("🚀 ᴜᴘᴅᴀᴛᴇ ᴄʜᴀɴɴᴇʟ", url=config.UPDATE_LINK)],
        [InlineKeyboardButton("💬 sᴜᴘᴘᴏʀᴛ ɢʀᴏᴜᴘ", url=config.SUPPORT_LINK)],
    ])


def help_keyboard() -> InlineKeyboardMarkup:
    rows = []
    for key, (label, _) in COMMAND_GUIDES.items():
        rows.append([InlineKeyboardButton(label, callback_data=f"guide_{key}")])
    rows.append([InlineKeyboardButton("⬅️ ʙᴀᴄᴋ ᴛᴏ sᴛᴀʀᴛ", callback_data="back_start")])
    return InlineKeyboardMarkup(rows)


def fsub_keyboard() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(label, url=url)]
        for label, url in config.FSUB_BUTTONS
    ]
    rows.append([InlineKeyboardButton("💬 sᴜᴘᴘᴏʀᴛ ɢʀᴏᴜᴘ", url=config.SUPPORT_LINK)])
    rows.append([InlineKeyboardButton("✅ ᴛʀʏ ᴀɢᴀɪɴ / ᴊᴏɪɴᴇᴅ", callback_data="check_fsub")])
    return InlineKeyboardMarkup(rows)


async def build_accounts_page(page: int):
    all_accs = await get_all_accounts()
    per_page = 5
    total = len(all_accs)

    if total == 0:
        text = q_wrap(
            "「 **ᴀᴄᴄᴏᴜɴᴛs ʟɪsᴛ** »\n\n"
            "✦ ᴅᴀᴛᴀʙᴀsᴇ ᴍᴇɪɴ ᴀʙʜɪ ᴋᴏɪ ᴀᴄᴄᴏᴜɴᴛ ɴᴀʜɪ ʜᴀɪ.\n"
            "✦ ɴᴇᴡ ᴀᴄᴄᴏᴜɴᴛ ᴊᴏᴅɴᴇ ᴋᴇ ʟɪʏᴇ `➕ ᴀᴅᴅ ᴀᴄᴄᴏᴜɴᴛ` ᴅᴀʙᴀᴇɪɴ."
        )
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("➕ ᴀᴅᴅ ᴀᴄᴄᴏᴜɴᴛ", callback_data="add_account_start")],
            [InlineKeyboardButton("⬅️ ʙᴀᴄᴋ ᴛᴏ sᴛᴀʀᴛ", callback_data="back_start")],
        ])
        return text, kb

    total_pages = max(1, math.ceil(total / per_page))
    page = max(0, min(page, total_pages - 1))
    chunk = all_accs[page * per_page : (page + 1) * per_page]

    lines = [f"「 **ᴀᴄᴄᴏᴜɴᴛs ʟɪsᴛ (ᴘᴀɢᴇ {page + 1}/{total_pages})** »\n"]
    buttons = []

    for idx, acc in enumerate(chunk, start=page * per_page + 1):
        name = acc.get("name") or "Unknown"
        username = acc.get("username") or "ɴᴏ_ᴜsᴇʀɴᴀᴍᴇ"
        uid = acc.get("user_id") or acc.get("uid") or "ɴ/ᴀ"
        number = acc.get("number") or acc.get("phone") or "ɴ/ᴀ"
        s_str = acc.get("string") or acc.get("session_string") or ""
        short_str = f"{s_str[:8]}...{s_str[-6:]}" if len(s_str) > 15 else (s_str or "ɴ/ᴀ")

        btn_label = f"👤 {name} • {username} • {uid} • {number} • {short_str}"
        lines.append(
            f"✦ **{idx}.** `{name}` | `{username}` | `{uid}` | `{number}` | `{short_str}`"
        )
        buttons.append([InlineKeyboardButton(btn_label, callback_data=f"acc_detail_{idx - 1}")])

    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton("⬅️ ᴘʀᴇᴠ", callback_data=f"acc_page_{page - 1}"))
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton("➡️ ɴᴇxᴛ", callback_data=f"acc_page_{page + 1}"))
    if nav_row:
        buttons.append(nav_row)

    buttons.append([InlineKeyboardButton("⬅️ ʙᴀᴄᴋ ᴛᴏ sᴛᴀʀᴛ", callback_data="back_start")])
    return q_wrap("\n".join(lines)), InlineKeyboardMarkup(buttons)
