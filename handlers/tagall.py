import asyncio
import html
import logging
import random
import time

from pyrogram import filters
from pyrogram.enums import ChatMemberStatus, ParseMode
from pyrogram.errors import FloodWait
from pyrogram.types import InlineKeyboardMarkup

from buttons import styled_button
from config import START_IMAGE
from player_ui import stylize

LOGGER = logging.getLogger(__name__)

_PENDING = {}
_LAST_USED = {}
_ACTIVE_RUNS = {}
_STOP_REQUESTED = set()
_PENDING_TTL = 300
_CHAT_COOLDOWN = 20
_MAX_MEMBERS = 5
_MIN_BATCH_DELAY = 10
_MAX_BATCH_DELAY = 15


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


async def _send_with_floodwait(client, chat_id, text):
    while True:
        try:
            return await client.send_message(
                chat_id,
                text,
                parse_mode=ParseMode.HTML,
                disable_web_page_preview=True,
            )
        except FloodWait as exc:
            wait_for = max(1, int(getattr(exc, "value", getattr(exc, "x", 1))))
            LOGGER.warning("TagAll FloodWait in %s: sleeping %ss", chat_id, wait_for)
            await asyncio.sleep(wait_for)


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
        if chat_id in _ACTIVE_RUNS:
            return await message.reply_text("A TagAll session is already running. Use /stoputag to stop it.")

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
        custom_text = custom_text[:350]

        _PENDING[(chat_id, user_id)] = {
            "text": custom_text,
            "created": now,
        }

        caption = (
            f"📣 <b>{stylize('TAG ALL MEMBERS')}</b>\n"
            "━━━━━━━━━━━━━━━━━━\n"
            "Choose how many members to mention in each message.\n"
            "<b>1</b> = one member per message; <b>5</b> = five members per message.\n"
            "A 10–15 second pause is added between messages.\n\n"
            f"<b>Message:</b> {html.escape(custom_text)}\n"
            "━━━━━━━━━━━━━━━━━━\n"
            f"⚡ <i>{stylize('Powered by V3 Music | GOVIND BOTS')}</i>"
        )
        try:
            await client.send_photo(
                chat_id,
                photo=START_IMAGE,
                caption=caption,
                parse_mode=ParseMode.HTML,
                reply_markup=_limit_keyboard(chat_id, user_id),
            )
        except Exception:
            LOGGER.warning("TagAll start image could not be sent; using text fallback.", exc_info=True)
            await message.reply_text(
                caption,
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
            return await message.reply_text("Only group admins can stop TagAll.")
        key = message.chat.id
        _PENDING.pop((key, message.from_user.id), None)
        if key in _ACTIVE_RUNS:
            _STOP_REQUESTED.add(key)
            return await message.reply_text("🛑 TagAll will stop after the current message.")
        await message.reply_text("🛑 Pending TagAll selection cancelled.")

    @app.on_callback_query(filters.regex(r"^tagcancel\\|"))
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
            if query.message.photo:
                await query.message.edit_caption("🛑 TagAll selection cancelled.")
            else:
                await query.message.edit_text("🛑 TagAll selection cancelled.")
        except Exception:
            try:
                await query.message.edit_reply_markup(reply_markup=None)
            except Exception:
                pass

    @app.on_callback_query(filters.regex(r"^taglimit\\|"))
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
        if chat_id in _ACTIVE_RUNS:
            return await query.answer("A TagAll session is already running.", show_alert=True)

        await query.answer("Collecting group members…")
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
            async for member in client.get_chat_members(chat_id):
                user = member.user
                if not user or user.is_bot or user.is_deleted or user.id == user_id:
                    continue
                candidates.append(user)

            if not candidates:
                _PENDING.pop((chat_id, user_id), None)
                return await query.message.reply_text("I couldn't find eligible members to mention.")

            _PENDING.pop((chat_id, user_id), None)
            _LAST_USED[chat_id] = time.monotonic()
            _ACTIVE_RUNS[chat_id] = True
            _STOP_REQUESTED.discard(chat_id)

            try:
                if query.message.photo:
                    await query.message.edit_caption(
                        f"✅ TagAll started. Batch size: <b>{limit}</b> member(s) per message.\n"
                        f"👥 Members found: <b>{len(candidates)}</b>\n"
                        "Use /stoputag to stop.",
                        parse_mode=ParseMode.HTML,
                        reply_markup=None,
                    )
                else:
                    await query.message.edit_text(
                        f"✅ TagAll started. Batch size: <b>{limit}</b> member(s) per message.\n"
                        f"👥 Members found: <b>{len(candidates)}</b>\n"
                        "Use /stoputag to stop.",
                        parse_mode=ParseMode.HTML,
                        reply_markup=None,
                    )
            except Exception:
                pass

            total_sent = 0
            total_members = len(candidates)
            for offset in range(0, total_members, limit):
                if chat_id in _STOP_REQUESTED:
                    break

                batch = candidates[offset:offset + limit]
                mentions = [
                    f'<a href="tg://user?id={user.id}">{html.escape(user.first_name or "Member")}</a>'
                    for user in batch
                ]
                batch_number = (offset // limit) + 1
                total_batches = (total_members + limit - 1) // limit
                body = (
                    f"✨ <b>{stylize('V3 MUSIC TAGALL')}</b>\n"
                    "━━━━━━━━━━━━━━━━━━\n"
                    f"💬 <b>Message:</b> {html.escape(pending['text'])}\n\n"
                    f"👥 <b>Members ({offset + 1}–{offset + len(batch)} of {total_members}):</b> "
                    f"{', '.join(mentions)}\n"
                    f"📨 <i>Batch {batch_number}/{total_batches}</i>\n"
                    "━━━━━━━━━━━━━━━━━━"
                )
                await _send_with_floodwait(client, chat_id, body)
                total_sent += len(batch)

                if offset + limit < total_members and chat_id not in _STOP_REQUESTED:
                    await asyncio.sleep(random.randint(_MIN_BATCH_DELAY, _MAX_BATCH_DELAY))

            if chat_id in _STOP_REQUESTED:
                await client.send_message(
                    chat_id,
                    f"🛑 TagAll stopped. Mentioned {total_sent} of {total_members} members.",
                )
            else:
                await client.send_message(
                    chat_id,
                    f"✅ TagAll completed. Mentioned all {total_sent} eligible members.",
                )
        except Exception:
            LOGGER.exception("TagAll failed in chat %s", chat_id)
            await query.message.reply_text(
                "❌ TagAll failed. Check that the bot is an admin and can access the group member list."
            )
        finally:
            _ACTIVE_RUNS.pop(chat_id, None)
            _STOP_REQUESTED.discard(chat_id)
