import logging

from pyrogram import Client, filters
from pyrogram.types import Message

from config import API_ID, API_HASH, OWNER_ID
from database.clone_db import get_clone_by_assistant_slot
from clone_manager import clone_manager
from database.clone_assistant_db import (
    save_clone_assistant,
    get_clone_assistant,
    delete_clone_assistant,
)

LOGGER = logging.getLogger(__name__)
WAITING = {}
SESSION_COMMANDS = [
    *(f"clonestring{slot}" for slot in range(1, 6)),
    *(f"clearclonestring{slot}" for slot in range(1, 6)),
    "clonestrings",
    "cancel",
]


def _is_owner(message: Message) -> bool:
    return bool(message.from_user and int(message.from_user.id) == int(OWNER_ID))


def register_clone_assistant_handlers(app):
    for slot in range(1, 6):

        async def add_session(client, message: Message, assistant_slot=slot):
            if not message.from_user or not _is_owner(message):
                return await message.reply_text("❌ Owner only.")
            parts = (message.text or "").split(None, 1)
            session = parts[1].strip() if len(parts) > 1 else None
            if not session:
                WAITING[int(message.from_user.id)] = assistant_slot
                return await message.reply_text(
                    f"🔐 Send the Pyrogram user session for clone assistant {assistant_slot}. "
                    "It will be validated, stored encrypted, and the session message deleted.\n"
                    "Use /cancel to cancel."
                )
            WAITING.pop(int(message.from_user.id), None)
            await _validate_and_save(message, assistant_slot, session)

        app.on_message(filters.command(f"clonestring{slot}") & filters.private)(add_session)

        async def clear_session(client, message: Message, assistant_slot=slot):
            if not message.from_user or not _is_owner(message):
                return await message.reply_text("❌ Owner only.")
            WAITING.pop(int(message.from_user.id), None)
            await delete_clone_assistant(assistant_slot)
            await message.reply_text(
                f"✅ Clone assistant {assistant_slot} session removed. "
                "Restart the service to apply the change."
            )

        app.on_message(filters.command(f"clearclonestring{slot}") & filters.private)(clear_session)

    @app.on_message(filters.command("clonestrings") & filters.private)
    async def list_sessions(_, message: Message):
        if not message.from_user or not _is_owner(message):
            return await message.reply_text("❌ Owner only.")
        lines = ["**Clone assistant sessions (maximum 5):**"]
        for slot in range(1, 6):
            saved = await get_clone_assistant(slot)
            lines.append(f"{slot}. {'✅ Configured' if saved else '❌ Not configured'}")
        await message.reply_text("\n".join(lines))

    @app.on_message(filters.command("cancel") & filters.private)
    async def cancel_assistant_session(_, message: Message):
        if not message.from_user:
            return
        uid = int(message.from_user.id)
        if uid in WAITING:
            WAITING.pop(uid, None)
            await message.reply_text("❎ Clone assistant session input cancelled.")

    waiting_for_assistant_session = filters.create(
        lambda _, __, message: bool(
            message.from_user and message.from_user.id in WAITING
        )
    )

    @app.on_message(
        filters.private
        & filters.text
        & waiting_for_assistant_session
        & ~filters.command(SESSION_COMMANDS),
        group=1,
    )
    async def receive_session(_, message: Message):
        if not message.from_user:
            return
        uid = int(message.from_user.id)
        slot = WAITING.get(uid)
        if not slot:
            return
        if not _is_owner(message):
            WAITING.pop(uid, None)
            return await message.reply_text("❌ Owner only.")
        WAITING.pop(uid, None)
        await _validate_and_save(message, slot, (message.text or "").strip())


async def _validate_and_save(message, slot, session):
    status = await message.reply_text(f"⏳ Validating clone assistant {slot} session...")
    worker = None
    try:
        worker = Client(
            f"v3_clone_assistant_check_{slot}",
            api_id=API_ID,
            api_hash=API_HASH,
            session_string=session,
            in_memory=True,
            no_updates=True,
        )
        await worker.start()
        me = await worker.get_me()
        if me.is_bot:
            raise ValueError("A user-account session is required.")
        await worker.stop()
        worker = None
        await save_clone_assistant(slot, session, message.from_user.id, me.id)
        try:
            await message.delete()
        except Exception:
            pass

        clone_data = await get_clone_by_assistant_slot(slot)
        if clone_data:
            token = clone_data.get("bot_token")
            if token in clone_manager.clients_by_token:
                await clone_manager.stop_clone(token)
            started = await clone_manager.start_clone(clone_data)
            clone_status = (
                "\n🤖 Assigned clone started with this assistant."
                if started
                else "\n⚠️ Session saved, but the assigned clone could not start. Check hosting logs."
            )
        else:
            clone_status = "\nNo clone is assigned to this slot yet."

        await status.edit_text(
            f"✅ Clone assistant {slot} session saved securely. "
            f"Account ID: {me.id}.{clone_status}"
        )
    except Exception as exc:
        LOGGER.exception("Clone assistant %s session validation failed.", slot)
        try:
            await message.delete()
        except Exception:
            pass
        await status.edit_text(
            f"❌ Could not validate assistant {slot} session "
            f"({type(exc).__name__}). Check that it is a valid Pyrogram user session."
        )
    finally:
        if worker is not None:
            try:
                if worker.is_connected:
                    await worker.stop()
            except Exception:
                LOGGER.exception("Clone assistant validation client cleanup failed.")
