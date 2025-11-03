from fastapi import Header, HTTPException, status
from typing import Optional

async def get_current_user(authorization: Optional[str] = Header(None)):
    """
    Demo auth: expects header 'Authorization: user:<user_id>'
    Example: Authorization: user:alice
    """
    if authorization and authorization.startswith("user:"):
        return {"user_id": authorization.split(":", 1)[1]}
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid auth token. Expected header 'Authorization: user:<user_id>'",
    )

async def websocket_authenticate(token: Optional[str]):
    if token and token.startswith("user:"):
        return token.split(":", 1)[1]
    return None
