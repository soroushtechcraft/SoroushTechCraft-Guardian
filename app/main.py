import logging

from fastapi import FastAPI, HTTPException

from app.config import get_settings
from app.services.network import InvalidTargetError, inspect_tls, lookup_dns

settings = get_settings()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("guardian")

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Read-only network intelligence API for authorized assessments.",
)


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
        return {"hostname": hostname, "records": records}
    except InvalidTargetError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("DNS lookup failed")
        raise HTTPException(status_code=502, detail="DNS lookup failed.") from exc


@app.get(f"{settings.api_v1_prefix}/network/tls/{{hostname}}", tags=["network"])
def tls_inspection(hostname: str) -> dict:
    try:
        return inspect_tls(hostname, settings.network_timeout_seconds)
    except InvalidTargetError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except (OSError, TimeoutError) as exc:
        raise HTTPException(status_code=502, detail="TLS connection failed or timed out.") from exc
    except Exception as exc:
        logger.exception("TLS inspection failed")
        raise HTTPException(status_code=502, detail="TLS inspection failed.") from exc
