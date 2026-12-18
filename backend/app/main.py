import os
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.database import Base, engine
from app.models import agreement as agreement_model  # noqa: F401
from app.models import complaint as complaint_model  # noqa: F401
from app.models import notification as notification_model  # noqa: F401
from app.models import property as property_model  # noqa: F401
from app.models import rent_payment as rent_payment_model  # noqa: F401
from app.models import tenant as tenant_model  # noqa: F401
from app.models import user as user_model  # noqa: F401
from app.routes.agreements import router as agreements_router
from app.routes.ai import router as ai_router
from app.routes.auth import router as auth_router
from app.routes.complaints import router as complaints_router
from app.routes.notifications import router as notifications_router
from app.routes.properties import router as properties_router
from app.routes.rent import router as rent_router
from app.routes.tenants import router as tenants_router

load_dotenv()

os.makedirs(os.path.join("uploads", "properties"), exist_ok=True)
os.makedirs(os.path.join("uploads", "agreements"), exist_ok=True)
os.makedirs(os.path.join("uploads", "complaints"), exist_ok=True)

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="RentMate AI API",
    description="Backend API for RentMate AI - Rental Management Platform",
    version="1.0.0",
)

frontend_origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:5500")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:8080",
        "http://localhost:8080",
        "http://127.0.0.1:5500",
        "http://localhost:5500",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

app.include_router(auth_router)
app.include_router(properties_router)
app.include_router(tenants_router)
app.include_router(agreements_router)
app.include_router(rent_router)
app.include_router(complaints_router)
app.include_router(notifications_router)
app.include_router(ai_router)


@app.get("/", tags=["Health"])
def root():
    return {
        "message": "RentMate AI backend is running",
        "status": "ok",
    }


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "healthy"}