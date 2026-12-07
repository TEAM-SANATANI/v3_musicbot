import os
import tempfile
import logging

from pyrogram import filters
from pyrogram.types import (
    ChatMemberUpdated,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from pyrogram.enums import ChatMemberStatus, ChatMembersFilter
from PIL import Image, ImageDraw, ImageFont
from datetime import datetime
from zoneinfo import ZoneInfo
from config import SUPPORT_CHAT, SUPPORT_CHANNEL
from database.clone_db import get_clone_by_bot_id
from owner_manager import get_owner_url

LOGGER = logging.getLogger(__name__)

WELCOME_IMAGE = "assets/welcome.png"



def get_font(size):
    paths = [
        "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in paths:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def fit_font(draw, text, max_width, size=27):
    while size >= 13:
        font = get_font(size)
        bbox = draw.textbbox((0, 0), text, font=font)
        if bbox[2] - bbox[0] <= max_width:
            return font
        size -= 1
    return get_font(13)


def create_welcome_image(user_photo, user, chat):
    if not os.path.exists(WELCOME_IMAGE):
        raise FileNotFoundError(f"Welcome template not found: {WELCOME_IMAGE}")

    image = Image.open(WELCOME_IMAGE).convert("RGBA")
    base_w, base_h = 1536, 1024
    sx = image.width / base_w
    sy = image.height / base_h

    def pos(x, y):
        return (int(x * sx), int(y * sy))

    draw = ImageDraw.Draw(image)

    if user_photo and os.path.isfile(user_photo):
        try:
            avatar = Image.open(user_photo).convert("RGB")
            w, h = avatar.size
            crop = min(w, h)
            left = (w - crop) // 2
            top = (h - crop) // 2
            avatar = avatar.crop((left, top, left + crop, top + crop))

            diameter = int(460 * sx)
            avatar = avatar.resize((diameter, diameter), Image.Resampling.LANCZOS)

            mask = Image.new("L", (diameter, diameter), 0)
            ImageDraw.Draw(mask).ellipse((0, 0, diameter - 1, diameter - 1), fill=255)

            center_x, center_y = pos(450, 445)
            x = center_x - diameter // 2
            y = center_y - diameter // 2
            image.paste(avatar, (x, y), mask)
        except Exception as exc:
            LOGGER.warning("Failed to process user photo: %s", exc)

    cover_x1, cover_y1 = pos(1050, 280)
    cover_x2, cover_y2 = pos(1490, 620)
    draw.rounded_rectangle(
        (cover_x1, cover_y1, cover_x2, cover_y2),
        radius=int(12 * sx),
        fill=(5, 3, 24, 255),
    )

    name = " ".join(p for p in (user.first_name, user.last_name) if p) or "Unknown"
    user_id = str(user.id)
    username = f"@{user.username}" if user.username else "Not set"
    group_name = chat.title or "Unknown Group"
    joined = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %b %Y")

    values = [
        (name, 305, (0, 210, 255, 255)),
        (user_id, 370, (255, 45, 230, 255)),
        (username, 435, (0, 255, 210, 255)),
        (group_name, 500, (255, 190, 30, 255)),
        (joined, 565, (255, 65, 220, 255)),
    ]

    draw = ImageDraw.Draw(image)
    for text, y, color in values:
        x, y_pos = pos(1090, y)
        font = fit_font(draw, text, max_width=int(360 * sx), size=int(26 * sx))
        draw.text((x, y_pos), text, font=font, fill=color)

    output = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    output_path = output.name
    output.close()
    image.convert("RGB").save(output_path, "PNG")
    return output_path


async def get_public_links(client):
    me = await client.get_me()
    clone = await get_clone_by_bot_id(me.id)
    if clone:
        owner_username = (clone.get('owner_username') or '').strip().lstrip('@')
        owner_id = clone.get('owner_user_id') or clone.get('owner_id')
        owner_url = 'https://t.me/' + owner_username if owner_username else 'tg://user?id=' + str(int(owner_id))
        return {'owner': owner_url, 'support': clone.get('support_group') or SUPPORT_CHAT, 'channel': clone.get('support_channel') or SUPPORT_CHANNEL}
    return {'owner': await get_owner_url(), 'support': SUPPORT_CHAT, 'channel': SUPPORT_CHANNEL}

async def get_group_owner_button(client, chat):
    try:
        async for admin in client.get_chat_members(chat.id, filter=ChatMembersFilter.ADMINISTRATORS):
            if admin.status == ChatMemberStatus.OWNER:
                user = admin.user
                url = 'https://t.me/' + user.username if user.username else 'tg://user?id=' + str(user.id)
                return InlineKeyboardButton('👑 Group Owner', url=url)
    except Exception as exc:
        LOGGER.warning('Could not fetch group owner: %s', exc)
    return None

def register_welcome_handlers(app):
    @app.on_chat_member_updated(filters.group)
    async def welcome_new_member(client, member: ChatMemberUpdated):
        try:
            if not member.new_chat_member:
                return

            new_status = member.new_chat_member.status
            old_status = member.old_chat_member.status if member.old_chat_member else None

            if new_status not in (ChatMemberStatus.MEMBER, ChatMemberStatus.RESTRICTED):
                return

            if old_status in (
                ChatMemberStatus.MEMBER,
                ChatMemberStatus.ADMINISTRATOR,
                ChatMemberStatus.OWNER,
                ChatMemberStatus.RESTRICTED,
            ):
                return

            user = member.new_chat_member.user
            chat = member.chat

            if user.is_bot:
                return

            user_photo = None
            welcome_path = None

            try:
                if user.photo:
                    photo_fd, user_photo = tempfile.mkstemp(
                        prefix=f"welcome_user_{user.id}_",
                        suffix=".jpg",
                    )
                    os.close(photo_fd)
                    downloaded_photo = await client.download_media(
                        user.photo.big_file_id,
                        file_name=user_photo,
                    )
                    if (
                        downloaded_photo
                        and os.path.isfile(downloaded_photo)
                        and os.path.getsize(downloaded_photo) > 0
                    ):
                        user_photo = downloaded_photo
                    else:
                        user_photo = None

                welcome_path = create_welcome_image(user_photo, user, chat)

                owner_btn = await get_group_owner_button(client, chat)
                links = await get_public_links(client)
                buttons = [
                    [InlineKeyboardButton('👨‍💻 Bot Owner', url=links['owner'])],
                    [InlineKeyboardButton('🛠 Support Group', url=links['support']), InlineKeyboardButton('📢 Channel', url=links['channel'])],
                ]
                if owner_btn:
                    buttons.insert(0, [owner_btn])

                await client.send_photo(
                    chat.id,
                    photo=welcome_path,
                    caption=f"**✨ Welcome** {user.mention} **to** **{chat.title}**!",
                    reply_markup=InlineKeyboardMarkup(buttons),
                )

            except Exception:
                LOGGER.exception("Welcome message failed in %s", chat.id)
                try:
                    owner_btn = await get_group_owner_button(client, chat)
                    links = await get_public_links(client)
                    fallback_buttons = [
                        [InlineKeyboardButton("👨‍💻 Bot Owner", url=links["owner"])],
                        [InlineKeyboardButton("🛠 Support Group", url=links["support"]), InlineKeyboardButton("📢 Channel", url=links["channel"])],
                    ]
                    if owner_btn:
                        fallback_buttons.insert(0, [owner_btn])
                    await client.send_message(
                        chat.id,
                        f"✨ Welcome {user.mention} to {chat.title}!",
                        reply_markup=InlineKeyboardMarkup(fallback_buttons),
                    )
                except Exception:
                    LOGGER.exception("Fallback welcome message failed in %s", chat.id)

            finally:
                if user_photo and os.path.exists(user_photo):
                    try:
                        os.remove(user_photo)
                    except Exception:
                        pass
                if welcome_path and os.path.exists(welcome_path):
                    try:
                        os.remove(welcome_path)
                    except Exception:
                        pass

        except Exception:
            LOGGER.exception("Error in welcome handler")
