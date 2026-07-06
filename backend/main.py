import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from routers import upload, profiling, analysis, export

app = FastAPI(
    title="Diagnóstico Catálogos v2",
    version="2.0.0",
    description="Motor de diagnóstico de calidad para catálogos de materiales y servicios.",
)

# CORS: solo necesario en desarrollo (en prod, frontend y API comparten origen)
_env = os.getenv("ENVIRONMENT", "development")
_cors_origins = (
    ["*"]
    if _env == "development"
    else [os.getenv("ALLOWED_ORIGIN", "https://diagnostico.stockgi.com")]
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router, prefix="/api", tags=["upload"])
app.include_router(profiling.router, prefix="/api", tags=["profiling"])
app.include_router(analysis.router, prefix="/api", tags=["analysis"])
app.include_router(export.router, prefix="/api", tags=["export"])


@app.get("/api/health", tags=["health"])
def health():
    return {"status": "ok", "version": "2.0.0"}


# Servir React SPA en producción (debe ir DESPUÉS de las rutas /api)
_static = Path(__file__).parent / "static"
if _static.exists():
    app.mount("/assets", StaticFiles(directory=str(_static / "assets")), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str):
        return FileResponse(str(_static / "index.html"))
