from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from auth_utils import decode_token
from database import get_db

router = APIRouter()

# username -> WebSocket
connected: dict[str, WebSocket] = {}

@router.websocket("/ws/{token}")
async def websocket_endpoint(websocket: WebSocket, token: str):
    username = decode_token(token)
    if not username:
        await websocket.close(code=4001)
        return

    await websocket.accept()
    connected[username] = websocket

    # deliver any pending requests
    db = get_db()
    pending = db.execute(
        "SELECT from_username FROM pending_requests WHERE to_username=?",
        (username,)
    ).fetchall()
    for req in pending:
        await websocket.send_json({
            "type": "ping_request",
            "from": req["from_username"]
        })
    db.execute("DELETE FROM pending_requests WHERE to_username=?", (username,))
    db.commit()
    db.close()

    try:
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type")

            if msg_type == "ping":
                target = data.get("to")
                db = get_db()
                target_user = db.execute(
                    "SELECT username FROM users WHERE username=?", (target,)
                ).fetchone()
                db.close()
                if not target_user:
                    await websocket.send_json({"type": "error", "message": "User not found"})
                    continue
                if target in connected:
                    await connected[target].send_json({
                        "type": "ping_request",
                        "from": username
                    })
                else:
                    db = get_db()
                    db.execute(
                        "INSERT INTO pending_requests (from_username, to_username) VALUES (?,?)",
                        (username, target)
                    )
                    db.commit()
                    db.close()
                    await websocket.send_json({"type": "info", "message": "User offline, request queued"})

            elif msg_type == "ping_response":
                target = data.get("to")
                accepted = data.get("accepted", False)
                if target in connected:
                    await connected[target].send_json({
                        "type": "ping_response",
                        "from": username,
                        "accepted": accepted
                    })

            elif msg_type == "key_exchange":
                target = data.get("to")
                if target in connected:
                    await connected[target].send_json({
                        "type": "key_exchange",
                        "from": username,
                        "key": data.get("key")
                    })

            elif msg_type == "message":
                target = data.get("to")
                if target in connected:
                    await connected[target].send_json({
                        "type": "message",
                        "from": username,
                        "payload": data.get("payload")
                    })

    except WebSocketDisconnect:
        connected.pop(username, None)