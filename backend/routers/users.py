from fastapi import APIRouter, HTTPException, Header
from database import get_db
from auth_utils import decode_token

router = APIRouter()

def get_current_user(authorization: str = Header(...)):
    token = authorization.replace("Bearer ", "")
    username = decode_token(token)
    if not username:
        raise HTTPException(status_code=401, detail="Invalid token")
    return username

@router.get("/search")
def search_user(q: str, authorization: str = Header(...)):
    me = get_current_user(authorization)
    db = get_db()
    user = db.execute(
        "SELECT name, username FROM users WHERE username=? AND username!=?",
        (q, me)
    ).fetchone()
    db.close()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {"name": user["name"], "username": user["username"]}