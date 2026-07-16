from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import alerts, auth, dockets, law_firms, pipeline, service_defect, watchlists
from app.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="美国法院跨境司法风险 AI 预警系统",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(dockets.router)
app.include_router(watchlists.router)
app.include_router(alerts.router)
app.include_router(law_firms.router)
app.include_router(service_defect.router)
app.include_router(pipeline.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name, "env": settings.app_env}
