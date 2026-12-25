"""Web API and static site.

    python server.py            # then open http://127.0.0.1:8000

Submitted messages are analyzed in memory. They are never logged or saved.
"""

from __future__ import annotations

import hmac
import json
import logging
import os
import secrets
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Cookie, Depends, FastAPI, HTTPException, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from scamshield import config
from scamshield.catalogue import RULE_REASONS
from scamshield.pipeline import Analyzer
from scamshield.schemas import Language, SecurityReport
from scamshield.verdict import LEVEL_OF_RULE, RULE_ORDER

log = logging.getLogger("scamshield.server")
WEB = Path(__file__).resolve().parent / "web"
PAGES = {"": "index.html", "how": "how.html", "registry": "registry.html", "evaluation": "evaluation.html"}
SESSION_COOKIE = "scamshield_session"


class State:
    """The analyzer plus the loading status of its optional AI parts."""

    def __init__(self) -> None:
        self.analyzer = Analyzer()
        self.ai = "off"  # off, loading, ready, failed
        self.guidance = "off"
        self.ai_lock = threading.Lock()  # one GPU, one answer at a time
        self.sessions: set[str] = set()
        self.failed_logins: list[float] = []

    def load_ai(self) -> None:
        """Runs in the background, so the site is usable while the model loads."""
        if config.INDEX_DIR.exists():
            self.guidance = "loading"
            try:
                from scamshield.rag import Retriever

                self.analyzer.retriever = Retriever()
                self.guidance = "ready"
            except Exception:
                log.exception("Could not load the guideline index")
                self.guidance = "failed"
        if config.LLM_MODEL:
            self.ai = "loading"
            try:
                from scamshield.llm import HuggingFaceModel

                self.analyzer.llm = HuggingFaceModel(config.LLM_MODEL)
                self.ai = "ready"
            except Exception:
                log.exception("Could not load the language model")
                self.ai = "failed"


state = State()


@asynccontextmanager
async def lifespan(_: FastAPI):
    threading.Thread(target=state.load_ai, daemon=True).start()
    yield


app = FastAPI(title="ScamShield AI", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


def signed_in(session: str | None) -> bool:
    return not config.DEMO_PASSWORD or (session is not None and session in state.sessions)


def require_access(scamshield_session: str | None = Cookie(default=None)) -> None:
    if not signed_in(scamshield_session):
        raise HTTPException(401, "PASSWORD_REQUIRED")


class LoginRequest(BaseModel):
    password: str = Field(max_length=200)


class AnalyzeRequest(BaseModel):
    message: str = Field(min_length=1, max_length=config.MAX_MESSAGE_CHARS)
    sender: str = Field(default="", max_length=60)
    language: Language | None = None
    use_ai: bool = False


@app.get("/api/status")
def status(scamshield_session: str | None = Cookie(default=None)) -> dict:
    return {
        "signed_in": signed_in(scamshield_session),
        "ai": state.ai,
        "ai_model": config.LLM_MODEL.split("/")[-1] if state.ai == "ready" else "",
        "guidance": state.guidance,
        "max_chars": config.MAX_MESSAGE_CHARS,
    }


@app.post("/api/login")
def login(body: LoginRequest, request: Request, response: Response) -> dict:
    now = time.monotonic()
    state.failed_logins = [t for t in state.failed_logins if now - t < 60]
    if len(state.failed_logins) >= 10:
        raise HTTPException(429, "TOO_MANY_ATTEMPTS")
    if config.DEMO_PASSWORD and not hmac.compare_digest(body.password.encode(), config.DEMO_PASSWORD.encode()):
        state.failed_logins.append(now)
        raise HTTPException(401, "WRONG_PASSWORD")
    token = secrets.token_urlsafe(32)
    state.sessions.add(token)
    https = request.headers.get("x-forwarded-proto", request.url.scheme) == "https"
    response.set_cookie(SESSION_COOKIE, token, httponly=True, samesite="strict", secure=https, max_age=8 * 3600)
    return {"signed_in": True}


@app.post("/api/analyze", dependencies=[Depends(require_access)])
async def analyze(body: AnalyzeRequest) -> SecurityReport:
    def work() -> SecurityReport:
        if body.use_ai and state.ai == "ready":
            with state.ai_lock:
                return state.analyzer.analyze(body.message, body.sender, body.language, use_llm=True)
        return state.analyzer.analyze(body.message, body.sender, body.language, use_llm=False)

    try:
        return await run_in_threadpool(work)
    except ValueError as error:
        raise HTTPException(422, str(error)) from None


@app.get("/api/registry", dependencies=[Depends(require_access)])
def registry() -> list[dict]:
    return [i.model_dump(mode="json", exclude={"aliases", "brand_tokens"}) for i in state.analyzer.registry.institutions]


@app.get("/api/rules", dependencies=[Depends(require_access)])
def rules(language: Language = "en") -> list[dict]:
    return [
        {"id": rule, "level": LEVEL_OF_RULE[rule[0]].value, "reason": RULE_REASONS[rule][language]}
        for rule in RULE_ORDER
    ]


@app.get("/api/evaluation", dependencies=[Depends(require_access)])
def evaluation() -> list[dict]:
    files = sorted(config.RESULTS_DIR.glob("*__*.json"))
    return [json.loads(f.read_text(encoding="utf-8")) for f in files]


@app.get("/")
@app.get("/{page}")
def page(page: str = "") -> FileResponse:
    if page not in PAGES:
        raise HTTPException(404, "Not found")
    return FileResponse(WEB / PAGES[page])


app.mount("/static", StaticFiles(directory=WEB / "static"), name="static")


if __name__ == "__main__":
    import uvicorn

    logging.basicConfig(level=logging.INFO)
    # 127.0.0.1: only this computer can connect. For a demo, use scripts/demo.py.
    uvicorn.run(app, host="127.0.0.1", port=int(os.getenv("PORT", "8000")))
