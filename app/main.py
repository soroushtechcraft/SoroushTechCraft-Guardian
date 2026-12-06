import logging
import secrets
import time
from collections import defaultdict, deque

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.services.network import InvalidTargetError, inspect_tls, lookup_dns
from app.services.storage import record_audit

settings = get_settings()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("guardian")
_rate_windows: dict[str, deque[float]] = defaultdict(deque)


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Read-only network intelligence API for authorized assessments.",
)


@app.middleware("http")
async def api_security_middleware(request: Request, call_next):
    """Apply optional API-key authentication and a per-client in-memory rate limit."""
    if request.url.path not in ("/health", "/ready"):
        if settings.api_key is not None:
            supplied = request.headers.get("X-API-Key", "")
            expected = settings.api_key.get_secret_value()
            if not supplied or not secrets.compare_digest(supplied, expected):
                record_audit("api", "http.auth", request.url.path, "rejected")
                return JSONResponse(status_code=401, content={"detail": "Invalid or missing API key."})

        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        window = _rate_windows[client_ip]
        while window and now - window[0] >= 60:
            window.popleft()
        if len(window) >= settings.rate_limit_per_minute:
            record_audit(client_ip, "http.rate_limit", request.url.path, "rejected")
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Try again later."},
                headers={"Retry-After": "60"},
            )
        window.append(now)

    response = await call_next(request)
    return response


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": "guardian"}


@app.get("/ready", tags=["system"])
def ready() -> dict[str, str]:
    return {"status": "ready", "environment": settings.environment}


@app.get(f"{settings.api_v1_prefix}/network/dns/{{hostname}}", tags=["network"])
def dns_lookup(hostname: str) -> dict:
    try:
        records = lookup_dns(hostname, settings.network_timeout_seconds, settings.max_dns_records)
        record_audit("api", "dns.lookup", hostname, "success")
        return {"hostname": hostname, "records": records}
    except InvalidTargetError as exc:
        record_audit("api", "dns.lookup", hostname, "rejected")
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        record_audit("api", "dns.lookup", hostname, "error")
        logger.exception("DNS lookup failed")
        raise HTTPException(status_code=502, detail="DNS lookup failed.") from exc


@app.get(f"{settings.api_v1_prefix}/network/tls/{{hostname}}", tags=["network"])
def tls_inspection(hostname: str) -> dict:
    try:
        result = inspect_tls(hostname, settings.network_timeout_seconds)
        record_audit("api", "tls.inspect", hostname, "success")
        return result
    except InvalidTargetError as exc:
        record_audit("api", "tls.inspect", hostname, "rejected")
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except (OSError, TimeoutError) as exc:
        record_audit("api", "tls.inspect", hostname, "error")
        raise HTTPException(status_code=502, detail="TLS connection failed or timed out.") from exc
    except Exception as exc:
        record_audit("api", "tls.inspect", hostname, "error")
        logger.exception("TLS inspection failed")
        raise HTTPException(status_code=502, detail="TLS inspection failed.") from exc
