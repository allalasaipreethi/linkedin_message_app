from motor.motor_asyncio import AsyncIOMotorClient
import os

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "messaging_db")

client = AsyncIOMotorClient(MONGODB_URI)
db = client[DB_NAME]

conversations_coll = db["conversations"]
messages_coll = db["messages"]

async def ensure_indexes():
    await conversations_coll.create_index([("participant_ids", 1), ("updated_at", -1)])
    await messages_coll.create_index([("conversation_id", 1), ("created_at", 1)])
