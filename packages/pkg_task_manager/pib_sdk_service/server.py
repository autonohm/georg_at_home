import logging
import os
import threading
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field

import pib_sdk
from pib_sdk import control as sdk_control

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("pib_sdk_service")

ROSBRIDGE_HOST = os.environ.get("PIB_HOST", "pib-backend-rosbridge-ws-1")
ROSBRIDGE_PORT = int(os.environ.get("PIB_PORT", "9090"))

app = FastAPI()
_lock = threading.Lock()
_write = None


def _get_write():
    """Verbindung zu rosbridge lazy aufbauen, damit der Start nicht vom Backend abhängt."""
    global _write
    if _write is None:
        log.info("connecting to rosbridge %s:%s", ROSBRIDGE_HOST, ROSBRIDGE_PORT)
        _write = sdk_control.Write(host=ROSBRIDGE_HOST, port=ROSBRIDGE_PORT)
    return _write


def _reset_write():
    global _write
    if _write is not None:
        try:
            _write.close()
        except Exception:
            pass
    _write = None


def _decode(value):
    """Tokens ({"__token__": "left_arm"}) wieder in echte SDK-Objekte umwandeln."""
    if isinstance(value, dict) and "__token__" in value:
        name = value["__token__"]
        for mod in (pib_sdk, sdk_control):
            if hasattr(mod, name):
                return getattr(mod, name)
        raise HTTPException(400, f"unknown token: {name}")
    if isinstance(value, list):
        return [_decode(v) for v in value]
    if isinstance(value, dict):
        return {k: _decode(v) for k, v in value.items()}
    return value


def _to_json(result):
    try:
        return jsonable_encoder(result)
    except Exception:
        return repr(result)


class Call(BaseModel):
    method: str
    args: list[Any] = Field(default_factory=list)
    kwargs: dict[str, Any] = Field(default_factory=dict)


@app.get("/health")
def health():
    return {"ok": True, "rosbridge": f"{ROSBRIDGE_HOST}:{ROSBRIDGE_PORT}"}


@app.post("/call")
def call(c: Call):
    if c.method.startswith("_"):
        raise HTTPException(400, "private methods are not allowed")
    args = [_decode(a) for a in c.args]
    kwargs = {k: _decode(v) for k, v in c.kwargs.items()}

    with _lock:  # eine rosbridge-Verbindung, Aufrufe der Reihe nach
        for attempt in (1, 2):
            try:
                fn = getattr(_get_write(), c.method, None)
                if not callable(fn):
                    raise HTTPException(404, f"Write has no method '{c.method}'")
                log.info("call %s args=%s kwargs=%s", c.method, args, kwargs)
                return {"result": _to_json(fn(*args, **kwargs))}
            except HTTPException:
                raise
            except Exception as e:
                log.exception("call failed (attempt %d)", attempt)
                _reset_write()  # beim zweiten Versuch neu verbinden
                if attempt == 2:
                    raise HTTPException(502, f"{type(e).__name__}: {e}")