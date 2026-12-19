import logging
import secrets
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from starlette.exceptions import HTTPException as StarletteHTTPException
from app.api import auth, chat, tickets, admin
from app.core.config import BOOTSTRAP_ADMIN_EMAIL, BOOTSTRAP_ADMIN_PASSWORD
from app.core.security import hash_password
from app.database import connect, init_db
from app.services.knowledge import KnowledgeBase

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("acme.support")
knowledge_base = None


@asynccontextmanager
async def lifespan(_app):
    global knowledge_base
    init_db()
    if BOOTSTRAP_ADMIN_EMAIL and BOOTSTRAP_ADMIN_PASSWORD:
        with connect() as db:
            if not db.execute("SELECT 1 FROM users WHERE email=?", (BOOTSTRAP_ADMIN_EMAIL,)).fetchone():
                db.execute("INSERT INTO users(email,full_name,password_hash,role) VALUES(?,?,?,'admin')",
                           (BOOTSTRAP_ADMIN_EMAIL, "Acme Administrator", hash_password(BOOTSTRAP_ADMIN_PASSWORD)))
                log.info("Bootstrapped the configured administrator account")
    knowledge_base = KnowledgeBase()
    log.info("Knowledge base loaded with %d chunks", len(knowledge_base.chunks))
    yield


app = FastAPI(title="Acme Smart Support API", version="2.0.0", description="Authenticated customer support chat, grounded answers, and ticket management.", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(tickets.router)
app.include_router(admin.router)


@app.middleware("http")
async def request_logging(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    log.info("request_id=%s method=%s path=%s status=%s", request_id, request.method, request.url.path, response.status_code)
    return response


@app.exception_handler(RequestValidationError)
async def validation_error(_request, exc):
    return JSONResponse(status_code=422, content=jsonable_encoder({"error": "validation_error", "detail": exc.errors()}))


@app.exception_handler(StarletteHTTPException)
async def http_error(_request, exc):
    return JSONResponse(status_code=exc.status_code, content={"error": "request_error", "detail": exc.detail}, headers=exc.headers)


@app.exception_handler(Exception)
async def unhandled_error(request, exc):
    request_id = request.headers.get("x-request-id") or "unavailable"
    log.exception("Unhandled error request_id=%s", request_id, exc_info=exc)
    return JSONResponse(status_code=500, content={"error": "internal_error", "request_id": request_id, "detail": "An unexpected error occurred"})


@app.get("/health", tags=["operations"])
def health():
    from app.core.config import GEMINI_API_KEY
    chunk_count = len(knowledge_base.chunks) if knowledge_base else 0
    return {"status": "ok", "knowledge_chunks": chunk_count, "knowledge_ready": chunk_count > 0,
            "vector_search": bool(knowledge_base and knowledge_base.index), "gemini_enabled": bool(GEMINI_API_KEY)}
