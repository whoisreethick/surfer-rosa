from fastapi import APIRouter, HTTPException
from database import get_db
from models import RegisterRequest, LoginRequest, Token
from auth_utils import hash_password, verify_password, create_access_token

router = APIRouter()

@router.post("/register", response_model=Token)
def register(req: RegisterRequest):
    db = get_db()
    existing = db.execute(
        "SELECT id FROM users WHERE username=? OR email=?",
        (req.username, req.email)
    ).fetchone()
    if existing:
        raise HTTPException(status_code=400, detail="Username or email already taken")
    db.execute(
        "INSERT INTO users (name, username, email, password_hash) VALUES (?,?,?,?)",
        (req.name, req.username, req.email, hash_password(req.password))
    )
    db.commit()
    db.close()
    token = create_access_token({"sub": req.username})
    return Token(access_token=token)

@router.post("/login", response_model=Token)
def login(req: LoginRequest):
    db = get_db()
    user = db.execute(
        "SELECT * FROM users WHERE username=?", (req.username,)
    ).fetchone()
    db.close()
    if not user or not verify_password(req.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_access_token({"sub": req.username})
    return Token(access_token=token)