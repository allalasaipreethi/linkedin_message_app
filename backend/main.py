from fastapi import FastAPI, Depends, WebSocket, WebSocketDisconnect, Query
from db import ensure_indexes, conversations_coll
from crud import create_conversation, get_conversations_for_user, create_message, get_messages
from schemas import CreateConversationIn, MessageIn
from websocket_manager import manager
from auth import get_current_user, websocket_authenticate
import uvicorn

app = FastAPI(title="LinkedIn Messaging API")

@app.on_event("startup")
async def startup():
    await ensure_indexes()

@app.post("/conversations")
async def api_create_conversation(payload: CreateConversationIn, user=Depends(get_current_user)):
    uid = user["user_id"]
    if uid not in payload.participant_ids:
        payload.participant_ids.insert(0, uid)
    conv = await create_conversation(payload.participant_ids, payload.title, payload.is_group)
    return {"conversation": conv}

@app.get("/conversations")
async def api_get_conversations(user=Depends(get_current_user)):
    uid = user["user_id"]
    convs = await get_conversations_for_user(uid)
    return {"conversations": convs}

@app.post("/messages")
async def api_send_message(payload: MessageIn, user=Depends(get_current_user)):
    uid = user["user_id"]
    m = await create_message(payload.conversation_id, uid, payload.text)
    conv = await conversations_coll.find_one({"_id": m["conversation_id"]})
    if conv:
        await manager.broadcast_conversation(conv["participant_ids"], {
            "type": "message:new",
            "message": {"_id": m["_id"], "text": m["text"], "sender_id": m["sender_id"]}
        })
    return {"message": m}

@app.get("/messages/{conversation_id}")
async def api_get_messages(conversation_id: str, user=Depends(get_current_user)):
    msgs = await get_messages(conversation_id)
    return {"messages": msgs}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, token: str = Query(None)):
    user_id = await websocket_authenticate(token)
    if not user_id:
        await websocket.close(code=1008)
        return
    await manager.connect(user_id, websocket)
    try:
        while True:
            await websocket.receive_text()  # no-op
    except WebSocketDisconnect:
        manager.disconnect(user_id, websocket)

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
