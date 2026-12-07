from config import MAIN_OWNER_ID, SUDO_USERS
from database.mongodb import database

sudo_collection = database["sudo_users"]


async def get_sudo_users():
    stored = await sudo_collection.distinct("_id")
    return sorted({int(uid) for uid in stored if str(uid).lstrip("-").isdigit()} | {int(uid) for uid in SUDO_USERS if int(uid) != int(MAIN_OWNER_ID)})


async def is_sudo_user(user_id):
    try:
        uid = int(user_id)
    except (TypeError, ValueError):
        return False
    if uid == int(MAIN_OWNER_ID) or uid in {int(x) for x in SUDO_USERS}:
        return True
    return await sudo_collection.find_one({"_id": uid}) is not None


async def add_sudo_user(user_id):
    uid = int(user_id)
    if uid == int(MAIN_OWNER_ID):
        return False
    await sudo_collection.update_one({"_id": uid}, {"$setOnInsert": {"_id": uid}}, upsert=True)
    return True


async def remove_sudo_user(user_id):
    uid = int(user_id)
    if uid == int(MAIN_OWNER_ID):
        return False
    await sudo_collection.delete_one({"_id": uid})
    return True
