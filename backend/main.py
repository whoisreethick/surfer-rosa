from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import init_db
from routers import auth, users, ws

app = FastAPI(title = "Ghost")

app.add_middleware(
    CORSMiddleware,
    allow_origins = ["http://localhost:5173"],
    allow_credentials = True,
    allow_methods = ["*"],
    allow_headers = ["*"],
)

@app.on_event("startup")
async def startup():
    init_db()
    
app.include_router(auth.router, prefix = "/auth", tags = ["auth"])
app.include_router(users.router, prefix = "/users", tags = ["users"])
app.include_router(ws.router, tags = ["websocket"])
