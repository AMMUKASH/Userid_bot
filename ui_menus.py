from dataclasses import dataclass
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


def _support_url() -> str:
    return (getattr(config, "SUPPORT", "") or getattr(config, "SUPPORT_LINK", "") or "").strip()


@dataclass
class Btn:
    text: str
    url: str | None = None
    callback_data: str | None = None
    style: str | None = None  # "danger" | "primary" | "success"

    def to_pyrogram(self) -> InlineKeyboardButton:
        kwargs = {}
        if self.url is not None:
            kwargs["url"] = self.url
        elif self.callback_data is not None:
            kwargs["callback_data"] = self.callback_data

        if getattr(config, "BUTTON_STYLE_SUPPORT", False) and self.style in VALID_STYLES:
            try:
                return InlineKeyboardButton(self.text, style=self.style, **kwargs)
            except TypeError:
                pass

        return InlineKeyboardButton(self.text, **kwargs)


def btn(
    text: str,
    url: str | None = None,
    callback_data: str | None = None,
    style: str | None = None,
) -> InlineKeyboardButton:
    return Btn(text=text, url=url, callback_data=callback_data, style=style).to_pyrogram()


def _link_buttons(fmt=lambda s: s) -> list[Btn]:
    owner_url = f"https://t.me/{config.OWNER_USERNAME.lstrip('@')}"
    updates_url = getattr(config, "UPDATE_LINK", "")
    support_url = _support_url()
    help_url = getattr(config, "HELP_LINK", "")

    links: list[Btn] = [
        Btn(fmt("👑 Owner"), url=owner_url, style="danger"),
    ]
    if updates_url:
        links.append(Btn(fmt("📢 Updates"), url=updates_url, style="primary"))
    if support_url:
        links.append(Btn(fmt("💬 Support"), url=support_url, style="primary"))
    if help_url:
        links.append(Btn(fmt("❓ Help"), url=help_url, style="success"))
    return links


COMMAND_GUIDES = {
    "profile": ("👤 ᴘʀᴏꜰɪʟᴇ", "ᴄᴏᴍᴘʟᴇᴛᴇ ᴘʀᴏꜰɪʟᴇ ᴏᴠᴇʀᴠɪᴇᴡ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴘʀᴏꜰɪʟᴇ</code>"),
    "whois": ("🔍 ᴡʜᴏɪs", "ᴜsᴇʀ ᴋɪ ᴅᴇᴛᴀɪʟᴇᴅ ᴘᴜʙʟɪᴄ ɪɴꜰᴏ ɴɪᴋᴀʟᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴡʜᴏɪs [@ᴜsᴇʀɴᴀᴍᴇ / ɪᴅ / ʀᴇᴘʟʏ]</code>"),
    "stalk": ("👁️ sᴛᴀʟᴋ", "ᴘᴜʙʟɪᴄ ᴘʀᴏꜰɪʟᴇ ᴄʜᴀɴɢᴇs & ᴅᴄ/sᴛᴀᴛᴜs sᴜᴍᴍᴀʀʏ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.sᴛᴀʟᴋ [@ᴜsᴇʀɴᴀᴍᴇ / ʀᴇᴘʟʏ]</code>"),
    "history": ("🕒 ʜɪsᴛᴏʀʏ", "ʀᴇᴄᴇɴᴛ ᴄʜᴀᴛ ᴀᴄᴛɪᴠɪᴛʏ sᴜᴍᴍᴀʀʏ ᴅᴇᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ʜɪsᴛᴏʀʏ [ʟɪᴍɪᴛ]</code>"),
    "afkstats": ("💤 ᴀꜰᴋsᴛᴀᴛs", "ᴀꜰᴋ sᴛᴀᴛɪsᴛɪᴄs ᴀᴜʀ ᴍᴇɴᴛɪᴏɴ ᴄᴏᴜɴᴛ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴀꜰᴋsᴛᴀᴛs</code>"),
    "myid": ("🆔 ᴍʏɪᴅ", "ᴀᴄᴄᴏᴜɴᴛ, ᴄʜᴀᴛ ᴀᴜʀ ʀᴇᴘʟɪᴇᴅ ᴜsᴇʀ ɪᴅ ᴅᴇᴛᴀɪʟs ᴅᴇᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴍʏɪᴅ</code>"),
    "emojify": ("✨ ᴇᴍᴏᴊɪꜰʏ", "ᴛᴇxᴛ ᴋᴏ sᴛʏʟɪsʜ ᴇᴍᴏᴊɪ ᴛᴇxᴛ ᴍᴇɪɴ ᴄᴏɴᴠᴇʀᴛ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴇᴍᴏᴊɪꜰʏ &lt;ᴛᴇxᴛ&gt;</code>"),
    "fontlist": ("🔤 ꜰᴏɴᴛʟɪsᴛ", "ᴀᴠᴀɪʟᴀʙʟᴇ ꜰᴏɴᴛs ʟɪsᴛ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ꜰᴏɴᴛʟɪsᴛ [ᴛᴇxᴛ]</code>"),
    "qr": ("📱 ǫʀ", "ᴛᴇxᴛ ʏᴀ ʟɪɴᴋ ᴋᴀ ǫʀ ᴄᴏᴅᴇ ɪᴍᴀɢᴇ ʙᴀɴᴀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ǫʀ &lt;ᴛᴇxᴛ/ʟɪɴᴋ&gt;</code>"),
    "translate": ("🌐 ᴛʀᴀɴsʟᴀᴛᴇ", "ᴍᴇssᴀɢᴇ ᴋᴏ ᴅᴜsʀɪ ʟᴀɴɢᴜᴀɢᴇ ᴍᴇɪɴ ᴛʀᴀɴsʟᴀᴛᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴛʀᴀɴsʟᴀᴛᴇ &lt;ʟᴀɴɢ&gt; &lt;ᴛᴇxᴛ&gt;</code>"),
    "security": ("🛡️ sᴇᴄᴜʀɪᴛʏ", "ᴀᴄᴄᴏᴜɴᴛ sᴇᴄᴜʀɪᴛʏ ᴏᴠᴇʀᴠɪᴇᴡ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.sᴇᴄᴜʀɪᴛʏ</code>"),
    "2fa": ("🔐 2ꜰᴀ", "ᴛᴡᴏ-sᴛᴇᴘ ᴠᴇʀɪꜰɪᴄᴀᴛɪᴏɴ sᴛᴀᴛᴜs ᴄʜᴇᴄᴋ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.2ꜰᴀ</code>"),
    "sessioncheck": ("💻 sᴇssɪᴏɴᴄʜᴇᴄᴋ", "ᴀᴄᴛɪᴠᴇ sᴇssɪᴏɴs & ᴅᴇᴠɪᴄᴇs ᴄʜᴇᴄᴋ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.sᴇssɪᴏɴᴄʜᴇᴄᴋ</code>"),
    "loginalert": ("🚨 ʟᴏɢɪɴᴀʟᴇʀᴛ", "ɴᴇᴡ ʟᴏɢɪɴ ɴᴏᴛɪꜰɪᴄᴀᴛɪᴏɴ ᴏɴ/ᴏꜰꜰ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ʟᴏɢɪɴᴀʟᴇʀᴛ [ᴏɴ/ᴏꜰꜰ]</code>"),
    "antispam": ("🚫 ᴀɴᴛɪsᴘᴀᴍ", "ɪɴᴄᴏᴍɪɴɢ sᴘᴀᴍ ꜰɪʟᴛᴇʀ ᴄᴏɴᴛʀᴏʟ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴀɴᴛɪsᴘᴀᴍ [ᴏɴ/ᴏꜰꜰ]</code>"),
    "antiforward": ("↪️ ᴀɴᴛɪꜰᴏʀᴡᴀʀᴅ", "ꜰᴏʀᴡᴀʀᴅᴇᴅ ᴍᴇssᴀɢᴇs ꜰɪʟᴛᴇʀ ᴄᴏɴᴛʀᴏʟ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴀɴᴛɪꜰᴏʀᴡᴀʀᴅ [ᴏɴ/ᴏꜰꜰ]</code>"),
    "blocklist": ("⛔ ʙʟᴏᴄᴋʟɪsᴛ", "ʙʟᴏᴄᴋᴇᴅ ᴜsᴇʀs ᴍᴀɴᴀɢᴇᴍᴇɴᴛ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ʙʟᴏᴄᴋʟɪsᴛ</code>"),
    "safemode": ("🛟 sᴀꜰᴇᴍᴏᴅᴇ", "sᴀꜰᴇ ᴀᴜᴛᴏᴍᴀᴛɪᴏɴ ᴍᴏᴅᴇ ᴄᴏɴᴛʀᴏʟ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.sᴀꜰᴇᴍᴏᴅᴇ [ᴏɴ/ᴏꜰꜰ]</code>"),
    "privacycheck": ("🔒 ᴘʀɪᴠᴀᴄʏᴄʜᴇᴄᴋ", "ᴘʀɪᴠᴀᴄʏ sᴇᴛᴛɪɴɢs ᴏᴠᴇʀᴠɪᴇᴡ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴘʀɪᴠᴀᴄʏᴄʜᴇᴄᴋ</code>"),
    "autoresponse": ("🤖 ᴀᴜᴛᴏʀᴇsᴘᴏɴsᴇ", "ᴄᴜsᴛᴏᴍ ᴀᴜᴛᴏ-ʀᴇᴘʟʏ ʀᴜʟᴇs ᴀᴅᴅ/ʟɪsᴛ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴀᴜᴛᴏʀᴇsᴘᴏɴsᴇ &lt;ᴛʀɪɢɢᴇʀ&gt; | &lt;ʀᴇᴘʟʏ&gt;</code>"),
    "myinfo": ("🪪 ᴍʏɪɴꜰᴏ", "ᴀᴘɴᴇ ᴀᴄᴄᴏᴜɴᴛ ᴋɪ ᴘᴜʀɪ ᴅᴇᴛᴀɪʟs ᴀᴜʀ ʙɪᴏ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴍʏɪɴꜰᴏ</code>"),
    "setname": ("✏️ sᴇᴛɴᴀᴍᴇ", "ᴀᴘɴᴀ ᴘʀᴏꜰɪʟᴇ ꜰɪʀsᴛ ɴᴀᴍᴇ ᴄʜᴀɴɢᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.sᴇᴛɴᴀᴍᴇ &lt;ɴᴀᴍᴇ&gt;</code>"),
    "setbio": ("📝 sᴇᴛʙɪᴏ", "ᴀᴘɴᴀ ᴘʀᴏꜰɪʟᴇ ʙɪᴏ ᴜᴘᴅᴀᴛᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.sᴇᴛʙɪᴏ &lt;ʙɪᴏ&gt;</code>"),
    "setpic": ("🖼️ sᴇᴛᴘɪᴄ", "ʀᴇᴘʟɪᴇᴅ ᴘʜᴏᴛᴏ ᴋᴏ ᴘʀᴏꜰɪʟᴇ ᴘɪᴄ sᴇᴛ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> ᴘʜᴏᴛᴏ ᴘᴀʀ ʀᴇᴘʟʏ + <code>.sᴇᴛᴘɪᴄ</code>"),
    "delpic": ("🗑️ ᴅᴇʟᴘɪᴄ", "ᴄᴜʀʀᴇɴᴛ ᴘʀᴏꜰɪʟᴇ ᴘʜᴏᴛᴏ ᴅᴇʟᴇᴛᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴅᴇʟᴘɪᴄ</code>"),
    "username": ("🏷️ ᴜsᴇʀɴᴀᴍᴇ", "ᴀᴘɴᴀ ᴘᴜʙʟɪᴄ ᴜsᴇʀɴᴀᴍᴇ ᴄʜᴀɴɢᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴜsᴇʀɴᴀᴍᴇ &lt;ɴᴇᴡ_ᴜsᴇʀɴᴀᴍᴇ&gt;</code>"),
    "info": ("ℹ️ ɪɴꜰᴏ", "ᴜsᴇʀ ᴋɪ ʙᴀsɪᴄ ᴀᴄᴄᴏᴜɴᴛ ɪɴꜰᴏ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ɪɴꜰᴏ [@ᴜsᴇʀɴᴀᴍᴇ/ɪᴅ/ʀᴇᴘʟʏ]</code>"),
    "clone": ("🧬 ᴄʟᴏɴᴇ", "ᴋɪsɪ ᴜsᴇʀ ᴋɪ ᴘʀᴏꜰɪʟᴇ ᴄʟᴏɴᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> ᴜsᴇʀ ᴋᴇ ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + <code>.ᴄʟᴏɴᴇ</code>"),
    "restclone": ("♻️ ʀᴇsᴛᴄʟᴏɴᴇ", "ᴄʟᴏɴᴇ ᴋᴀʀɴᴇ sᴇ ᴘᴇʜʟᴇ ᴋɪ ᴘʀᴏꜰɪʟᴇ ᴡᴀᴘᴀs ʟᴀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ʀᴇsᴛᴄʟᴏɴᴇ</code>"),
    "premiumon": ("💎 ᴘʀᴇᴍɪᴜᴍᴏɴ", "ᴘʀᴇᴍɪᴜᴍ ᴘʀᴇꜰᴇʀᴇɴᴄᴇ ᴍᴏᴅᴇ ᴏɴ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴘʀᴇᴍɪᴜᴍᴏɴ</code>"),
    "premiumoff": ("⚪ ᴘʀᴇᴍɪᴜᴍᴏꜰꜰ", "ᴘʀᴇᴍɪᴜᴍ ᴘʀᴇꜰᴇʀᴇɴᴄᴇ ᴍᴏᴅᴇ ᴏꜰꜰ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴘʀᴇᴍɪᴜᴍᴏꜰꜰ</code>"),
    "block": ("🔨 ʙʟᴏᴄᴋ", "ᴋɪsɪ ᴜsᴇʀ ᴋᴏ ʙʟᴏᴄᴋ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ʙʟᴏᴄᴋ &lt;ᴜsᴇʀ_ɪᴅ&gt;</code> ʏᴀ ʀᴇᴘʟʏ"),
    "unblock": ("🔓 ᴜɴʙʟᴏᴄᴋ", "ʙʟᴏᴄᴋᴇᴅ ᴜsᴇʀ ᴋᴏ ᴜɴʙʟᴏᴄᴋ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴜɴʙʟᴏᴄᴋ &lt;ᴜsᴇʀ_ɪᴅ&gt;</code> ʏᴀ ʀᴇᴘʟʏ"),
    "blocked": ("📃 ʙʟᴏᴄᴋᴇᴅ", "ʙʟᴏᴄᴋᴇᴅ ᴜsᴇʀs ᴋɪ ʟɪsᴛ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ʙʟᴏᴄᴋᴇᴅ</code>"),
    "clearblocked": ("🧹 ᴄʟᴇᴀʀʙʟᴏᴄᴋᴇᴅ", "sᴀʙʜɪ ʙʟᴏᴄᴋᴇᴅ ᴜsᴇʀs ᴋᴏ ᴜɴʙʟᴏᴄᴋ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴄʟᴇᴀʀʙʟᴏᴄᴋᴇᴅ</code>"),
    "sessions": ("📱 sᴇssɪᴏɴs", "ᴀᴄᴛɪᴠᴇ ʟᴏɢɪɴ ᴅᴇᴠɪᴄᴇs ᴀᴜʀ sᴇssɪᴏɴs ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.sᴇssɪᴏɴs</code>"),
    "privacy": ("🕵️ ᴘʀɪᴠᴀᴄʏ", "ᴘʀɪᴠᴀᴄʏ ᴀᴜʀ ᴅᴍ ᴘʀᴏᴛᴇᴄᴛɪᴏɴ sᴛᴀᴛᴜs ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴘʀɪᴠᴀᴄʏ</code>"),
    "dmprivacyon": ("🛡️ ᴅᴍᴘʀɪᴠᴀᴄʏᴏɴ", "ᴅᴍ ᴘʀɪᴠᴀᴄʏ ᴘʀᴏᴛᴇᴄᴛɪᴏɴ ᴏɴ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴅᴍᴘʀɪᴠᴀᴄʏᴏɴ</code>"),
    "dmprivacyoff": ("🔓 ᴅᴍᴘʀɪᴠᴀᴄʏᴏꜰꜰ", "ᴅᴍ ᴘʀɪᴠᴀᴄʏ ᴘʀᴏᴛᴇᴄᴛɪᴏɴ ᴏꜰꜰ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴅᴍᴘʀɪᴠᴀᴄʏᴏꜰꜰ</code>"),
    "dmapprove": ("✅ ᴅᴍᴀᴘᴘʀᴏᴠᴇ", "ᴜsᴇʀ ᴋᴏ ᴅᴍ ᴋᴇ ʟɪʏᴇ ᴀᴘᴘʀᴏᴠᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴅᴍᴀᴘᴘʀᴏᴠᴇ</code>"),
    "dmunapprove": ("❌ ᴅᴍᴜɴᴀᴘᴘʀᴏᴠᴇ", "ᴜsᴇʀ ᴋᴏ ᴅᴍ ʟɪsᴛ sᴇ ʜᴀᴛᴀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴅᴍᴜɴᴀᴘᴘʀᴏᴠᴇ</code>"),
    "save": ("💾 sᴀᴠᴇ", "ʀᴇᴘʟɪᴇᴅ ᴍᴇssᴀɢᴇ ᴋᴏ sᴀᴠᴇᴅ ᴍᴇssᴀɢᴇs ᴍᴇɪɴ ʙʜᴇᴊᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + <code>.sᴀᴠᴇ</code>"),
    "del": ("🧽 ᴅᴇʟ", "ʀᴇᴘʟɪᴇᴅ ᴍᴇssᴀɢᴇ ᴀᴜʀ ᴄᴏᴍᴍᴀɴᴅ ᴅᴇʟᴇᴛᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + <code>.ᴅᴇʟ</code>"),
    "edit": ("✍️ ᴇᴅɪᴛ", "ᴀᴘɴᴇ ᴘᴜʀᴀɴᴇ ᴍᴇssᴀɢᴇ ᴋᴏ ᴇᴅɪᴛ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + <code>.ᴇᴅɪᴛ &lt;ɴᴇᴡ ᴛᴇxᴛ&gt;</code>"),
    "pin": ("📌 ᴘɪɴ", "ʀᴇᴘʟɪᴇᴅ ᴍᴇssᴀɢᴇ ᴋᴏ ᴄʜᴀᴛ ᴍᴇɪɴ ᴘɪɴ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + <code>.ᴘɪɴ</code>"),
    "unpin": ("📍 ᴜɴᴘɪɴ", "ᴘɪɴɴᴇᴅ ᴍᴇssᴀɢᴇ ᴋᴏ ᴜɴᴘɪɴ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴜɴᴘɪɴ</code>"),
    "purge": ("🔥 ᴘᴜʀɢᴇ", "ʀᴇᴘʟɪᴇᴅ ᴍᴇssᴀɢᴇ sᴇ ᴄᴜʀʀᴇɴᴛ ᴛᴀᴋ ᴍᴇssᴀɢᴇs ᴅᴇʟᴇᴛᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + <code>.ᴘᴜʀɢᴇ</code>"),
    "tagall": ("📣 ᴛᴀɢᴀʟʟ", "ɢʀᴏᴜᴘ ᴍᴇᴍʙᴇʀs ᴋᴏ ʙᴀᴛᴄʜ ᴍᴇɪɴ ᴛᴀɢ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴛᴀɢᴀʟʟ [ᴍᴇssᴀɢᴇ]</code>"),
    "onetag": ("🎯 ᴏɴᴇᴛᴀɢ", "ᴇᴋ-ᴇᴋ ᴋᴀʀᴋᴇ ᴍᴇᴍʙᴇʀs ᴋᴏ ᴛᴀɢ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴏɴᴇᴛᴀɢ [ᴍᴇssᴀɢᴇ]</code>"),
    "vcloggeron": ("🎙️ ᴠᴄʟᴏɢɢᴇʀᴏɴ", "ᴠᴏɪᴄᴇ ᴄʜᴀᴛ ᴊᴏɪɴ/ʟᴇᴀᴠᴇ ʟᴏɢɢɪɴɢ ᴏɴ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴠᴄʟᴏɢɢᴇʀᴏɴ</code>"),
    "vcloggeroff": ("🔇 ᴠᴄʟᴏɢɢᴇʀᴏꜰꜰ", "ᴠᴏɪᴄᴇ ᴄʜᴀᴛ ʟᴏɢɢɪɴɢ ᴏꜰꜰ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴠᴄʟᴏɢɢᴇʀᴏꜰꜰ</code>"),
    "stop": ("🛑 sᴛᴏᴘ", "ᴄʜᴀʟ ʀᴀʜɪ ᴛᴀɢɢɪɴɢ ᴘʀᴏᴄᴇss ʀᴏᴋᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.sᴛᴏᴘ</code>"),
    "font": ("🔡 ꜰᴏɴᴛ", "ᴛᴇxᴛ ᴋᴏ sᴛʏʟɪsʜ sᴍᴀʟʟ ᴄᴀᴘs ꜰᴏɴᴛ ᴍᴇɪɴ ʙᴀᴅᴀʟᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ꜰᴏɴᴛ &lt;ᴛᴇxᴛ&gt;</code>"),
    "afk": ("🌙 ᴀꜰᴋ", "ᴀꜰᴋ ᴍᴏᴅᴇ ᴏɴ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴀꜰᴋ [ʀᴇᴀsᴏɴ]</code>"),
    "calc": ("🧮 ᴄᴀʟᴄ", "ᴍᴀᴛʜ ᴄᴀʟᴄᴜʟᴀᴛɪᴏɴ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴄᴀʟᴄ 10 + 20 * 2</code>"),
    "time": ("⏰ ᴛɪᴍᴇ", "ᴄᴜʀʀᴇɴᴛ ᴅᴀᴛᴇ & ᴛɪᴍᴇ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴛɪᴍᴇ</code>"),
    "weather": ("⛅ ᴡᴇᴀᴛʜᴇʀ", "ᴄɪᴛʏ ᴋᴀ ᴡᴇᴀᴛʜᴇʀ sᴛᴀᴛᴜs ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴡᴇᴀᴛʜᴇʀ &lt;ᴄɪᴛʏ&gt;</code>"),
    "id": ("🔢 ɪᴅ", "ᴄʜᴀᴛ, ᴜsᴇʀ ᴀᴜʀ ʀᴇᴘʟʏ ɪᴅ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ɪᴅ</code>"),
    "json": ("🧩 ᴊsᴏɴ", "ᴍᴇssᴀɢᴇ ᴋᴀ ʀᴀᴡ ᴊsᴏɴ ᴅᴀᴛᴀ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + <code>.ᴊsᴏɴ</code>"),
    "ping": ("⚡ ᴘɪɴɢ", "ᴜsᴇʀʙᴏᴛ ʀᴇsᴘᴏɴsᴇ sᴘᴇᴇᴅ (ᴍs) ᴄʜᴇᴄᴋ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴘɪɴɢ</code>"),
    "alive": ("💚 ᴀʟɪᴠᴇ", "ᴜsᴇʀʙᴏᴛ ᴀʟɪᴠᴇ sᴛᴀᴛᴜs ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴀʟɪᴠᴇ</code>"),
    "autoreply": ("💬 ᴀᴜᴛᴏʀᴇᴘʟʏ", "ᴄᴜsᴛᴏᴍ ᴀᴜᴛᴏ-ʀᴇᴘʟʏ ᴛʀɪɢɢᴇʀ sᴇᴛ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴀᴜᴛᴏʀᴇᴘʟʏ &lt;ᴛʀɪɢɢᴇʀ&gt; | &lt;ʀᴇᴘʟʏ&gt;</code>"),
    "autoseen": ("👀 ᴀᴜᴛᴏsᴇᴇɴ", "ᴀᴜᴛᴏ-sᴇᴇɴ ᴍᴏᴅᴇ ᴛᴏɢɢʟᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴀᴜᴛᴏsᴇᴇɴ</code>"),
    "nightmode": ("🌃 ɴɪɢʜᴛᴍᴏᴅᴇ", "ɴɪɢʜᴛ ᴍᴏᴅᴇ ᴛᴏɢɢʟᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ɴɪɢʜᴛᴍᴏᴅᴇ</code>"),
    "gcast": ("📢 ɢᴄᴀsᴛ", "ɢʀᴏᴜᴘs ᴍᴇɪɴ ʙʀᴏᴀᴅᴄᴀsᴛ ᴍᴇssᴀɢᴇ ʙʜᴇᴊᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ɢᴄᴀsᴛ &lt;ᴍᴇssᴀɢᴇ&gt;</code>"),
    "backup": ("🗄️ ʙᴀᴄᴋᴜᴘ", "ᴍᴏɴɢᴏᴅʙ ᴍᴇɪɴ sᴀᴠᴇᴅ ᴀᴄᴄᴏᴜɴᴛs ᴄᴏᴜɴᴛ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ʙᴀᴄᴋᴜᴘ</code>"),
    "restart": ("🔄 ʀᴇsᴛᴀʀᴛ", "ᴜsᴇʀʙᴏᴛ ʀᴇʟᴏᴀᴅ/ʀᴇsᴛᴀʀᴛ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ <b>ᴜsᴀɢᴇ:</b> <code>.ʀᴇsᴛᴀʀᴛ</code>"),
}


def q_wrap(text: str) -> str:
    return f"<blockquote>{text}</blockquote>"


def fsub_text() -> str:
    return q_wrap(
        "「 <b>ꜰᴏʀᴄᴇ sᴜʙsᴄʀɪʙᴇ ʀᴇǫᴜɪʀᴇᴅ</b> »\n\n"
        "✦ ʙᴏᴛ ᴜsᴇ ᴋᴀʀɴᴇ ᴋᴇ ʟɪʏᴇ ɴɪᴄʜᴇ ᴅɪʏᴇ ɢᴀʏᴇ ᴛɪɴᴏ ᴄʜᴀɴɴᴇʟs ᴊᴏɪɴ ᴋᴀʀᴇɪɴ:\n"
        "• <code>https://t.me/Novas_Store</code>\n"
        "• <code>https://t.me/Nova_coder</code>\n"
        "• <code>https://t.me/NovaBot_Update</code>\n\n"
        "✦ ᴊᴏɪɴ ᴋᴀʀɴᴇ ᴋᴇ ʙᴀᴀᴅ <code>✅ ᴊᴏɪɴᴇᴅ</code> ᴘᴀʀ ᴄʟɪᴄᴋ ᴋᴀʀᴇɪɴ."
    )


def fsub_keyboard(fmt=lambda s: s) -> InlineKeyboardMarkup:
    links: list[Btn] = [
        Btn("🛒 ɴᴏᴠᴀs sᴛᴏʀᴇ", url="https://t.me/Novas_Store", style="primary"),
        Btn("💻 ɴᴏᴠᴀ ᴄᴏᴅᴇʀ", url="https://t.me/Nova_coder", style="primary"),
        Btn("📢 ɴᴏᴠᴀʙᴏᴛ ᴜᴘᴅᴀᴛᴇ", url="https://t.me/NovaBot_Update", style="primary"),
    ]
    support_url = _support_url()
    if support_url:
        links.append(Btn(fmt("💬 Support"), url=support_url, style="primary"))

    rows = [[b.to_pyrogram()] for b in links]
    rows.append([btn("✅ ᴊᴏɪɴᴇᴅ", callback_data="fsub_verify", style="success")])
    return InlineKeyboardMarkup(rows)


def broadcast_footer_keyboard(fmt=lambda s: s) -> InlineKeyboardMarkup:
    links = _link_buttons(fmt)
    return InlineKeyboardMarkup([[b.to_pyrogram() for b in links]])


def start_caption() -> str:
    return q_wrap(
        "「 <b>ᴡᴇʟᴄᴏᴍᴇ ᴛᴏ ɴᴏᴠᴀ ᴜsᴇʀʙᴏᴛ ᴍᴀɴᴀɢᴇʀ</b> »\n\n"
        "✦ <b>sᴛᴀʀᴛ:</b> ᴀᴄᴛɪᴠᴇ &amp; ʀᴇᴀᴅʏ\n"
        f"✦ <b>ᴏᴡɴᴇʀ:</b> <code>{config.OWNER_USERNAME}</code>\n"
        "✦ <b>ᴄᴏᴍᴍᴀɴᴅs:</b> 70 ᴜsᴇʀʙᴏᴛ ᴄᴏᴍᴍᴀɴᴅs\n"
        "✦ <b>ᴍᴜʟᴛɪ-ᴀᴄᴄᴏᴜɴᴛ:</b> ᴘᴀɢɪɴᴀᴛᴇᴅ sᴜᴘᴘᴏʀᴛ\n\n"
        "<i>ɴɪᴄʜᴇ ᴅɪʏᴇ ɢᴀʏᴇ ʙᴜᴛᴛᴏɴs sᴇ ᴀᴄᴄᴏᴜɴᴛ, ʜᴇʟᴘ &amp; ᴄᴏᴍᴍᴀɴᴅ, ᴜᴘᴅᴀᴛᴇ/sᴜᴘᴘᴏʀᴛ ᴀᴜʀ ɢᴜɪᴅᴇ ᴏᴘᴇɴ ᴋᴀʀᴇɪɴ.</i>"
    )


def guide_text() -> str:
    return q_wrap(
        "「 <b>ᴀ ᴛᴏ ᴢ ʙᴏᴛ &amp; ᴜsᴇʀʙᴏᴛ ɢᴜɪᴅᴇ</b> »\n\n"
        "<b>🤖 ʙᴏᴛ ᴄᴏᴍᴍᴀɴᴅs:</b>\n"
        "• <code>/start</code> — ᴍᴀɪɴ ᴘᴀɴᴇʟ\n"
        "• <code>/account_list</code> — sᴀᴠᴇᴅ ᴀᴄᴄᴏᴜɴᴛs\n"
        "• <code>/add_account</code> — sᴛʀɪɴɢ sᴇssɪᴏɴ ᴘᴀsᴛᴇ ᴋᴀʀᴋᴇ ᴛᴜʀᴀɴᴛ ᴀᴄᴛɪᴠᴇ ᴋᴀʀᴇɪɴ\n"
        "• <code>/fsub</code> — ꜰᴏʀᴄᴇ sᴜʙsᴄʀɪʙᴇ ᴍᴇɴᴜ\n\n"
        "<b>⚡ ᴜsᴇʀʙᴏᴛ ᴄᴏᴍᴍᴀɴᴅs (ᴀ–ᴢ):</b>\n"
        "• <b>ᴀ:</b> .afk, .afkstats, .alive, .antiforward, .antispam, .autoreply, .autoresponse, .autoseen\n"
        "• <b>ʙ:</b> .backup, .block, .blocked, .blocklist\n"
        "• <b>ᴄ:</b> .calc, .clearblocked, .clone\n"
        "• <b>ᴅ:</b> .del, .delpic, .dmapprove, .dmprivacyoff, .dmprivacyon, .dmunapprove\n"
        "• <b>ᴇ:</b> .edit, .emojify\n"
        "• <b>ꜰ:</b> .font, .fontlist\n"
        "• <b>ɢ:</b> .gcast\n"
        "• <b>ʜ:</b> .history\n"
        "• <b>ɪ:</b> .id, .info\n"
        "• <b>ᴊ:</b> .json\n"
        "• <b>ʟ:</b> .loginalert\n"
        "• <b>ᴍ:</b> .myid, .myinfo\n"
        "• <b>ɴ:</b> .nightmode\n"
        "• <b>ᴏ:</b> .onetag\n"
        "• <b>ᴘ:</b> .pin, .ping, .premiumoff, .premiumon, .privacy, .privacycheck, .profile, .purge\n"
        "• <b>ǫ:</b> .qr\n"
        "• <b>ʀ:</b> .restclone, .restart\n"
        "• <b>s:</b> .safemode, .save, .security, .sessioncheck, .sessions, .setbio, .setname, .setpic, .stalk, .stop\n"
        "• <b>ᴛ:</b> .tagall, .time, .translate\n"
        "• <b>ᴜ:</b> .unblock, .unpin, .username\n"
        "• <b>ᴠ:</b> .vcloggeroff, .vcloggeron\n"
        "• <b>ᴡ:</b> .weather, .whois\n"
        "• <b>2:</b> .2fa"
    )


def userbot_full_help_text() -> str:
    return q_wrap(
        "「 <b>ᴜsᴇʀʙᴏᴛ ʜᴇʟᴘ &amp; ᴄᴏᴍᴍᴀɴᴅs (70)</b> »\n\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        "✦ <b>ᴛᴀɢɢɪɴɢ</b>\n"
        "┊ .tagall [msg] ┊ .onetag [msg] ┊ .stop\n\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        "✦ <b>ᴘʀᴏꜰɪʟᴇ &amp; ɪɴꜰᴏ</b>\n"
        "┊ .profile ┊ .whois ┊ .stalk ┊ .history\n"
        "┊ .myid ┊ .myinfo ┊ .info ┊ .setname\n"
        "┊ .setbio ┊ .setpic ┊ .delpic ┊ .username\n"
        "┊ .clone ┊ .restclone ┊ .premiumon ┊ .premiumoff\n\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        "✦ <b>sᴇᴄᴜʀɪᴛʏ &amp; ᴘʀɪᴠᴀᴄʏ</b>\n"
        "┊ .security ┊ .2fa ┊ .sessioncheck ┊ .loginalert\n"
        "┊ .antispam ┊ .antiforward ┊ .blocklist ┊ .safemode\n"
        "┊ .privacycheck ┊ .block ┊ .unblock ┊ .blocked\n"
        "┊ .clearblocked ┊ .sessions ┊ .privacy ┊ .dmprivacyon\n"
        "┊ .dmprivacyoff ┊ .dmapprove ┊ .dmunapprove\n\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        "✦ <b>ᴄʜᴀᴛ &amp; ᴠᴄ</b>\n"
        "┊ .save ┊ .del ┊ .edit ┊ .pin\n"
        "┊ .unpin ┊ .purge ┊ .vcloggeron ┊ .vcloggeroff\n\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        "✦ <b>ꜰᴜɴ &amp; ᴜᴛɪʟɪᴛʏ</b>\n"
        "┊ .emojify ┊ .fontlist ┊ .qr ┊ .translate\n"
        "┊ .font ┊ .afk ┊ .afkstats ┊ .calc\n"
        "┊ .time ┊ .weather ┊ .id ┊ .json\n"
        "┊ .ping ┊ .alive\n\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        "✦ <b>ᴀᴜᴛᴏᴍᴀᴛɪᴏɴ &amp; ᴀᴅᴠ</b>\n"
        "┊ .autoresponse ┊ .autoreply ┊ .autoseen\n"
        "┊ .nightmode ┊ .gcast ┊ .backup ┊ .restart\n\n"
        "━━━━━━━━━━━━━━━━━━"
    )


def start_keyboard(fmt=lambda s: s) -> InlineKeyboardMarkup:
    footer_row = [b.to_pyrogram() for b in _link_buttons(fmt)]

    return InlineKeyboardMarkup([
        [
            btn("➕ ᴀᴅᴅ ᴀᴄᴄᴏᴜɴᴛ", callback_data="add_account_start", style="success"),
            btn("📖 ʜᴇʟᴘ & ᴄᴏᴍᴍᴀɴᴅ", callback_data="open_help_p0", style="primary"),
        ],
        footer_row,
        [
            btn("📘 ɢᴜɪᴅᴇ", callback_data="open_guide", style="primary"),
        ],
        [
            btn("🔑 ᴄʀᴇᴀᴛᴇ sᴛʀɪɴɢ sᴇssɪᴏɴ", callback_data="create_string_session", style="success"),
        ],
    ])


def help_keyboard(page: int = 0, fmt=lambda s: s) -> InlineKeyboardMarkup:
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

    support_url = _support_url()
    if support_url:
        rows.append([btn(fmt("💬 Support"), url=support_url, style="primary")])

    return InlineKeyboardMarkup(rows)


async def build_accounts_page(page: int, fmt=lambda s: s):
    all_accs = await get_all_accounts()
    per_page = 6
    total = len(all_accs)
    support_url = _support_url()

    if total == 0:
        text = q_wrap(
            "「 <b>ᴀᴄᴄᴏᴜɴᴛs ʟɪsᴛ</b> »\n\n"
            "✦ ᴅᴀᴛᴀʙᴀsᴇ ᴍᴇɪɴ ᴀʙʜɪ ᴋᴏɪ ᴀᴄᴄᴏᴜɴᴛ ɴᴀʜɪ ʜᴀɪ.\n"
            "✦ ɴᴇᴡ ᴀᴄᴄᴏᴜɴᴛ ᴊᴏᴅɴᴇ ᴋᴇ ʟɪʏᴇ <code>➕ ᴀᴅᴅ ᴀᴄᴄᴏᴜɴᴛ</code> ᴅᴀʙᴀᴇɪɴ."
        )
        rows = [[btn("🏠 ᴍᴇɴᴜ", callback_data="back_start", style="danger")]]
        if support_url:
            rows.append([btn(fmt("💬 Support"), url=support_url, style="primary")])
        return text, InlineKeyboardMarkup(rows)

    total_pages = max(1, math.ceil(total / per_page))
    page = max(0, min(page, total_pages - 1))
    chunk = all_accs[page * per_page : (page + 1) * per_page]

    lines = [f"「 <b>ᴀᴄᴄᴏᴜɴᴛs ʟɪsᴛ (ᴘᴀɢᴇ {page + 1}/{total_pages})</b> »\n"]
    buttons = []

    for i in range(0, len(chunk), 3):
        row = []
        for offset, acc in enumerate(chunk[i : i + 3]):
            actual_idx = page * per_page + i + offset
            name = acc.get("name") or acc.get("first_name") or "Unknown"
            lines.append(f"✦ <b>{actual_idx + 1}.</b> <code>{name}</code>")
            row.append(btn(f"👤 {name}", callback_data=f"acc_detail_{actual_idx}", style="primary"))
        buttons.append(row)

    nav_row = []
    if page > 0:
        nav_row.append(btn("⬅️ ʙᴀᴄᴋ", callback_data=f"acc_page_{page - 1}", style="primary"))
    nav_row.append(btn("🏠 ᴍᴇɴᴜ", callback_data="back_start", style="danger"))
    if page < total_pages - 1:
        nav_row.append(btn("➡️ ɴᴇxᴛ", callback_data=f"acc_page_{page + 1}", style="primary"))
    buttons.append(nav_row)

    if support_url:
        buttons.append([btn(fmt("💬 Support"), url=support_url, style="primary")])

    return q_wrap("\n".join(lines)), InlineKeyboardMarkup(buttons)
