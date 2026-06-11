import threading
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.core.config import get_settings
from app.database import Base, SessionLocal, engine
from app.services.seed import seed_database

settings = get_settings()
app = FastAPI(title=settings.app_name, version="1.0.0", docs_url="/api/docs", openapi_url="/api/openapi.json")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _run_seed():
    """Run database creation and seeding in a background thread."""
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(bind=engine)
    # Run seeding in background thread to avoid blocking uvicorn startup
    t = threading.Thread(target=_run_seed, daemon=True)
    t.start()


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(router, prefix=settings.api_prefix)

