import html
import logging
import random
import time

from pyrogram import filters
from pyrogram.enums import ChatMemberStatus, ParseMode
from pyrogram.types import InlineKeyboardMarkup

from buttons import styled_button
from config import START_IMAGE
from player_ui import stylize

LOGGER = logging.getLogger(__name__)

_PENDING = {}
_LAST_USED = {}
_PENDING_TTL = 300
_CHAT_COOLDOWN = 20
_MAX_MEMBERS = 5


async def _is_admin(client, chat_id, user_id):
    try:
        member = await client.get_chat_member(chat_id, user_id)
        return member.status in (
            ChatMemberStatus.OWNER,
            ChatMemberStatus.ADMINISTRATOR,
        )
    except Exception:
        LOGGER.exception("TagAll admin check failed in %s", chat_id)
        return False


def _limit_keyboard(chat_id, user_id):
    return InlineKeyboardMarkup([
        [
            styled_button(
                str(limit),
                style="success" if limit <= 3 else "primary",
                callback_data=f"taglimit|{chat_id}|{user_id}|{limit}",
            )
            for limit in (1, 2, 3, 4, 5)
        ],
        [styled_button("✖ Cancel", style="danger", callback_data=f"tagcancel|{chat_id}|{user_id}")],
    ])


def register_tagall_handlers(app):
    @app.on_message(
        filters.command(
            ["tagall", "all", "tagmember", "utag", "uall"],
            prefixes=["/", "."],
        ) & filters.group
    )
    async def tagall_command(client, message):
        if not message.from_user:
            return await message.reply_text("Please use this command from your own account.")

        if not await _is_admin(client, message.chat.id, message.from_user.id):
            return await message.reply_text("Only group admins can use TagAll.")

        chat_id = message.chat.id
        user_id = message.from_user.id
        now = time.monotonic()
        last = _LAST_USED.get(chat_id, 0)
        if now - last < _CHAT_COOLDOWN:
            remaining = int(_CHAT_COOLDOWN - (now - last))
            return await message.reply_text(
                f"Please wait {remaining}s before using TagAll again."
            )

        parts = (message.text or "").split(maxsplit=1)
        custom_text = parts[1].strip() if len(parts) > 1 else ""
        if not custom_text:
            custom_text = "Hello everyone!"

        if len(custom_text) > 350:
            custom_text = custom_text[:350]

        _PENDING[(chat_id, user_id)] = {
            "text": custom_text,
            "created": now,
            "prompt_message_id": message.id,
        }

        await message.reply_text(
            "📣 <b>SELECT TAG LIMIT</b>\n\n"
            "Choose how many group members to mention (1–5).\n"
            "Your message will be sent with the V3 Music start image and styled font.\n\n"
            f"<b>Message:</b> {html.escape(custom_text)}",
            parse_mode=ParseMode.HTML,
            reply_markup=_limit_keyboard(chat_id, user_id),
        )

    @app.on_message(
        filters.command(
            ["stoputag", "stopuall", "offutag", "offuall", "utagoff", "ualloff", "stopall"],
            prefixes=["/", "."],
        ) & filters.group
    )
    async def stop_tagall_command(client, message):
        if not message.from_user or not await _is_admin(
            client, message.chat.id, message.from_user.id
        ):
            return await message.reply_text("Only group admins can cancel TagAll.")
        _PENDING.pop((message.chat.id, message.from_user.id), None)
        await message.reply_text("🛑 Pending TagAll selection cancelled.")

    @app.on_callback_query(filters.regex(r"^tagcancel\|"))
    async def tagall_cancel_callback(client, query):
        try:
            _, chat_text, user_text = query.data.split("|", 2)
            chat_id, user_id = int(chat_text), int(user_text)
        except (ValueError, AttributeError):
            return await query.answer("Invalid request.", show_alert=True)

        if query.message.chat.id != chat_id or query.from_user.id != user_id:
            return await query.answer("This selection belongs to another user.", show_alert=True)

        _PENDING.pop((chat_id, user_id), None)
        await query.answer("TagAll cancelled.")
        try:
            await query.message.edit_text("🛑 TagAll selection cancelled.")
        except Exception:
            try:
                await query.message.edit_reply_markup(reply_markup=None)
            except Exception:
                pass

    @app.on_callback_query(filters.regex(r"^taglimit\|"))
    async def tagall_limit_callback(client, query):
        try:
            _, chat_text, user_text, limit_text = query.data.split("|", 3)
            chat_id, user_id, limit = int(chat_text), int(user_text), int(limit_text)
        except (ValueError, AttributeError):
            return await query.answer("Invalid limit selection.", show_alert=True)

        if limit < 1 or limit > _MAX_MEMBERS:
            return await query.answer("Limit must be between 1 and 5.", show_alert=True)
        if query.message.chat.id != chat_id or query.from_user.id != user_id:
            return await query.answer("This selection belongs to another user.", show_alert=True)
        if not await _is_admin(client, chat_id, user_id):
            _PENDING.pop((chat_id, user_id), None)
            return await query.answer("Only group admins can use TagAll.", show_alert=True)

        pending = _PENDING.get((chat_id, user_id))
        if not pending or time.monotonic() - pending["created"] > _PENDING_TTL:
            _PENDING.pop((chat_id, user_id), None)
            return await query.answer("This selection expired. Run /tagall again.", show_alert=True)

        await query.answer("Preparing your message…")
        try:
            me = await client.get_me()
            bot_member = await client.get_chat_member(chat_id, me.id)
            if bot_member.status not in (
                ChatMemberStatus.OWNER,
                ChatMemberStatus.ADMINISTRATOR,
            ):
                return await query.message.reply_text(
                    "Please make V3 Music an admin so it can read the group member list."
                )

            candidates = []
            async for member in client.get_chat_members(chat_id, limit=200):
                user = member.user
                if not user or user.is_bot or user.id == user_id:
                    continue
                candidates.append(user)

            if not candidates:
                return await query.message.reply_text(
                    "I couldn't find eligible members to mention."
                )

            chosen = random.sample(candidates, min(limit, len(candidates)))
            mentions = [
                f'<a href="tg://user?id={user.id}">{html.escape(user.first_name or "Member")}</a>'
                for user in chosen
            ]

            custom_text = html.escape(pending["text"])
            caption = (
                f"✨ <b>{stylize('V3 MUSIC')}</b> ✨\n"
                "━━━━━━━━━━━━━━━━━━\n"
                f"💬 <b>{stylize('Message')}:</b> {custom_text}\n\n"
                f"👥 <b>{stylize('Members')}:</b> {', '.join(mentions)}\n"
                "━━━━━━━━━━━━━━━━━━\n"
                f"⚡ <i>{stylize('Powered by V3 Music | GOVIND BOTS')}</i>"
            )

            try:
                await client.send_photo(
                    chat_id,
                    photo=START_IMAGE,
                    caption=caption,
                    parse_mode=ParseMode.HTML,
                )
            except Exception:
                LOGGER.warning("TagAll start image could not be sent; using text fallback.", exc_info=True)
                await client.send_message(
                    chat_id,
                    caption,
                    parse_mode=ParseMode.HTML,
                    disable_web_page_preview=True,
                )

            _LAST_USED[chat_id] = time.monotonic()
            _PENDING.pop((chat_id, user_id), None)
            try:
                await query.message.edit_text(
                    f"✅ Tag message sent with {len(chosen)} mention(s)."
                )
            except Exception:
                try:
                    await query.message.edit_reply_markup(reply_markup=None)
                except Exception:
                    pass

        except Exception:
            LOGGER.exception("TagAll failed in chat %s", chat_id)
            await query.message.reply_text(
                "❌ TagAll failed. Check that the bot is an admin and can access the member list."
            )
