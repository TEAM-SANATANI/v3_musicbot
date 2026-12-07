import hashlib
import logging

from pyrogram import Client
from config import API_ID, API_HASH
from database.clone_db import (
    get_all_clones,
    MAX_CLONES,
    set_clone_assistant_slot,
    set_clone_bot_id,
)
from database.clone_assistant_db import get_clone_assistant
from stream import setup_stream

LOGGER = logging.getLogger(__name__)


class CloneManager:
    def __init__(self):
        self.clients = []
        self.clients_by_token = {}
        self.assistants_by_token = {}
        self.streams_by_token = {}
        self.stream = None
        self.assistant = None

    async def start_all(self, stream, assistant):
        self.stream = stream
        self.assistant = assistant
        clones = await get_all_clones()
        if not clones:
            LOGGER.info("No cloned bots found.")
            return

        occupied = set()
        for clone in clones:
            slot = clone.get("assistant_slot")
            if isinstance(slot, int) and 1 <= slot <= 5 and slot not in occupied:
                occupied.add(slot)
            else:
                available = next((n for n in range(1, 6) if n not in occupied), None)
                if available is None:
                    LOGGER.warning("No free clone assistant slot remains.")
                    continue
                clone["assistant_slot"] = available
                await set_clone_assistant_slot(clone["bot_token"], available)
                occupied.add(available)

        started = 0
        for clone in clones[:MAX_CLONES]:
            try:
                if await self.start_clone(clone):
                    started += 1
            except Exception:
                LOGGER.exception("Failed to start saved clone.")

        LOGGER.info("Clone startup completed: %s/%s started.", started, min(len(clones), MAX_CLONES))

    async def start_clone(self, clone: dict) -> bool:
        token = (clone or {}).get("bot_token")
        slot = (clone or {}).get("assistant_slot")
        if not token or not isinstance(slot, int) or not 1 <= slot <= 5:
            LOGGER.warning("Clone token or assistant slot missing.")
            return False
        if token in self.clients_by_token:
            return True
        if len(self.clients) >= MAX_CLONES:
            LOGGER.warning("Maximum clone limit reached.")
            return False

        session_string = await get_clone_assistant(slot)
        if not session_string:
            LOGGER.error(
                "Clone assistant slot %s is not configured. Add it with /clonestring%s.",
                slot, slot,
            )
            return False

        token_hash = hashlib.sha256(token.encode()).hexdigest()[:12]
        assistant = Client(
            f"v3_clone_assistant_{slot}",
            api_id=API_ID,
            api_hash=API_HASH,
            session_string=session_string,
            no_updates=False,
            in_memory=True,
        )
        stream = None
        client = Client(
            f"v3_clone_{token_hash}",
            api_id=API_ID,
            api_hash=API_HASH,
            bot_token=token,
            in_memory=True,
        )

        try:
            await assistant.start()
            from handlers.chatbot import register_chatbot_handlers
            register_chatbot_handlers(assistant)
            LOGGER.info("VIP-style chatbot enabled on clone assistant slot %s.", slot)
            stream = setup_stream(assistant)
            await stream.start()

            from handlers import register_handlers
            register_handlers(
                client,
                stream,
                assistant,
                include_clone=False,
            )

            await client.start()
            me = await client.get_me()
            await set_clone_bot_id(token, me.id)
            stream.bot_username = me.username

            self.clients.append(client)
            self.clients_by_token[token] = client
            self.assistants_by_token[token] = assistant
            self.streams_by_token[token] = stream

            LOGGER.info(
                "Clone started: @%s with dedicated assistant slot %s.",
                me.username or me.id,
                slot,
            )
            return True

        except Exception:
            LOGGER.exception("Clone startup failed for assistant slot %s.", slot)
            try:
                if getattr(client, "is_connected", False):
                    await client.stop()
            except Exception:
                LOGGER.exception("Clone bot cleanup failed.")
            if stream is not None:
                try:
                    await stream.shutdown()
                except Exception:
                    LOGGER.exception("Clone stream cleanup failed.")
            try:
                if getattr(assistant, "is_connected", False):
                    await assistant.stop()
            except Exception:
                LOGGER.exception("Clone assistant cleanup failed.")
            return False

    async def stop_clone(self, bot_token: str) -> bool:
        client = self.clients_by_token.pop(bot_token, None)
        if not client:
            return False

        assistant = self.assistants_by_token.pop(bot_token, None)
        stream = self.streams_by_token.pop(bot_token, None)

        try:
            if client.is_connected:
                await client.stop()
            if stream is not None:
                await stream.shutdown()
            if assistant is not None and assistant.is_connected:
                await assistant.stop()
        except Exception:
            LOGGER.exception("Failed to stop clone and its assistant.")
            return False

        if client in self.clients:
            self.clients.remove(client)
        return True

    async def stop_all(self):
        LOGGER.info("Stopping all cloned bots...")
        for token in list(self.clients_by_token.keys()):
            await self.stop_clone(token)
        self.clients.clear()
        self.clients_by_token.clear()
        self.assistants_by_token.clear()
        self.streams_by_token.clear()
        LOGGER.info("All cloned bots and dedicated assistants stopped.")


clone_manager = CloneManager()
