"""FastAPI application entry point — M1 Adapter Framework."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path

from app.config import settings
from app.database import init_db
from app.api import migrations, adapters
from app.profiler import router as profiler_router

app = FastAPI(
    title="D365 F&O Migration Accelerator — M1 Adapter Framework",
    version="1.0.0",
    description="Source connectivity layer with pluggable adapter framework. Strict M1 scope: Connection, Raw Schema, Sampling.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(migrations.router)
app.include_router(adapters.router)
app.include_router(profiler_router.router)

Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)

@app.on_event("startup")
async def startup():
    await init_db()

@app.get("/health")
async def health():
    return {"status": "healthy", "module": "M1-M2-MigrationAccelerator"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
