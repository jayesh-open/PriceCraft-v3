from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.core.config import settings
from app.core.database import connect_db, close_db
from app.routers import auth, users, roles, quotes, config, projects, audit, leads, workflows, dashboard
import os

app = FastAPI(title="PriceCraft API v3", version="3.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register all routers
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(roles.router)
app.include_router(quotes.router)
app.include_router(config.router)
app.include_router(projects.router)
app.include_router(audit.router)
app.include_router(leads.router)
app.include_router(workflows.router)
app.include_router(dashboard.router)

@app.on_event("startup")
async def startup():
    await connect_db()

@app.on_event("shutdown")
async def shutdown():
    await close_db()

@app.get("/api/health")
async def health():
    return {"status": "ok", "version": "3.0.0"}

# Serve static frontend in production
if os.path.exists("static"):
    app.mount("/", StaticFiles(directory="static", html=True), name="static")
