
import json
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from app.core.config import settings
from app.core.exceptions import AppException
from app.database import init_db
from app.routers import auth, markets, orders, wallet, comments, notifications
from app.routers import recommendations, profiles, follows, feed, moderation


def snake_to_camel(s: str) -> str:
    components = s.split('_')
    return components[0] + ''.join(x.title() for x in components[1:])


def convert_keys(obj):
    if isinstance(obj, dict):
        return {snake_to_camel(k): convert_keys(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [convert_keys(i) for i in obj]
    return obj


class CamelCaseMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        if response.headers.get("content-type", "").startswith("application/json"):
            body = b""
            async for chunk in response.body_iterator:
                if isinstance(chunk, str):
                    body += chunk.encode("utf-8")
                else:
                    body += chunk
            data = json.loads(body)
            converted = convert_keys(data)
            return JSONResponse(
                content=converted,
                status_code=response.status_code,
                headers=dict(response.headers),
            )
        return response


app = FastAPI(title=settings.PROJECT_NAME)

# CamelCase middleware (must be added before CORS so it wraps responses)
app.add_middleware(CamelCaseMiddleware)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global exception handler
@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "error": exc.message},
    )

# Startup Event
@app.on_event("startup")
async def startup_event():
    init_db()

# Routers
app.include_router(auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["auth"])
app.include_router(markets.router, prefix=f"{settings.API_V1_STR}/markets", tags=["markets"])
app.include_router(orders.router, prefix=f"{settings.API_V1_STR}/orders", tags=["orders"])
app.include_router(wallet.router, prefix=f"{settings.API_V1_STR}/wallet", tags=["wallet"])
app.include_router(comments.router, prefix=f"{settings.API_V1_STR}/comments", tags=["comments"])
app.include_router(notifications.router, prefix=f"{settings.API_V1_STR}/notifications", tags=["notifications"])
app.include_router(recommendations.router, prefix=f"{settings.API_V1_STR}/recommendations", tags=["recommendations"])
app.include_router(profiles.router, prefix=f"{settings.API_V1_STR}/profiles", tags=["profiles"])
app.include_router(follows.router, prefix=f"{settings.API_V1_STR}/follows", tags=["follows"])
app.include_router(feed.router, prefix=f"{settings.API_V1_STR}/feed", tags=["feed"])
app.include_router(moderation.router, prefix=f"{settings.API_V1_STR}/moderation", tags=["moderation"])

@app.get("/")
def read_root():
    return {"message": "Welcome to Prediction App Backend"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=settings.PORT)
