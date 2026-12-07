
import asyncio
import logging

from database.mongodb import database
import os

LOGGER = logging.getLogger(__name__)

MAX_CLONES = min(5, max(1, int(os.getenv("MAX_CLONES", "5"))))

clone_col = database["clones"]

_save_lock = asyncio.Lock()


async def save_clone(
    owner_id: int,
    bot_token: str,
    bot_username: str = None,
    bot_id: int = None,
):
    owner_id = int(owner_id)
    bot_token = bot_token.strip()

    if not bot_token:
        return False

    async with _save_lock:
        existing = await clone_col.find_one(
            {"bot_token": bot_token}
        )

        if existing:
            if existing.get("is_active", True):
                return False

            occupied = await clone_col.distinct(
                "assistant_slot",
                {"is_active": True, "assistant_slot": {"$ne": None}, "_id": {"$ne": existing["_id"]}},
            )
            available_slots = [slot for slot in range(1, 6) if slot not in occupied]
            if not available_slots:
                return False
            await clone_col.update_one(
                {"_id": existing["_id"]},
                {
                    "$set": {
                        "is_active": True,
                        "owner_id": owner_id,
                        "bot_username": bot_username,
                        "bot_id": int(bot_id) if bot_id else existing.get("bot_id"),
                        "assistant_slot": existing.get("assistant_slot") if existing.get("assistant_slot") in available_slots else available_slots[0],
                    }
                },
            )
            return True

        count = await count_active_clones()

        if count >= MAX_CLONES:
            return False

        occupied = await clone_col.distinct(
            "assistant_slot",
            {"is_active": True, "assistant_slot": {"$ne": None}},
        )
        available_slots = [slot for slot in range(1, 6) if slot not in occupied]
        if not available_slots:
            return False

        await clone_col.insert_one(
            {
                "owner_id": owner_id,
                "bot_token": bot_token,
                "bot_username": bot_username,
                "bot_id": int(bot_id) if bot_id else None,
                "assistant_slot": available_slots[0],
                "is_active": True,
            }
        )

        return True


async def get_all_clones():
    cursor = clone_col.find(
        {"is_active": True}
    ).sort("_id", 1)

    return await cursor.to_list(length=MAX_CLONES)


async def get_clone_by_token(bot_token: str):
    return await clone_col.find_one(
        {
            "bot_token": bot_token,
            "is_active": True,
        }
    )


async def remove_clone(bot_token: str):
    result = await clone_col.update_one(
        {
            "bot_token": bot_token,
            "is_active": True,
        },
        {
            "$set": {
                "is_active": False,
            }
        },
    )

    return result.modified_count > 0


async def is_token_exist(bot_token: str):
    data = await clone_col.find_one(
        {
            "bot_token": bot_token,
            "is_active": True,
        }
    )

    return bool(data)


async def count_active_clones():
    return await clone_col.count_documents(
        {"is_active": True}
    )


async def get_clones_by_owner(owner_id: int):
    cursor = clone_col.find(
        {
            "owner_id": int(owner_id),
            "is_active": True,
        }
    ).sort("_id", 1)

    return await cursor.to_list(length=MAX_CLONES)


async def set_clone_assistant_slot(bot_token: str, slot: int):
    await clone_col.update_one(
        {"bot_token": bot_token, "is_active": True},
        {"$set": {"assistant_slot": int(slot)}},
    )


async def get_clone_by_assistant_slot(slot: int):
    return await clone_col.find_one(
        {"assistant_slot": int(slot), "is_active": True}
    )



async def get_clone_by_bot_id(bot_id: int):
    return await clone_col.find_one(
        {"bot_id": int(bot_id), "is_active": True}
    )


async def update_clone_settings(bot_id: int, values: dict):
    allowed = {"owner_user_id", "owner_username", "support_group", "support_channel"}
    update = {key: value for key, value in values.items() if key in allowed}
    if not update:
        return False
    result = await clone_col.update_one(
        {"bot_id": int(bot_id), "is_active": True},
        {"$set": update},
    )
    return result.matched_count > 0



async def set_clone_bot_id(bot_token: str, bot_id: int):
    await clone_col.update_one(
        {"bot_token": bot_token, "is_active": True},
        {"$set": {"bot_id": int(bot_id)}},
    )
