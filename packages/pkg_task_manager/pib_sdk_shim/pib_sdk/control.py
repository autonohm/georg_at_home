import json
import logging
import os
import urllib.error
import urllib.request

logger = logging.getLogger(__name__)

_URL = os.environ.get("PIB_SDK_URL", "http://pib-sdk-service:8000").rstrip("/")
_TIMEOUT = float(os.environ.get("PIB_SDK_TIMEOUT", "30"))


class _Token:
    """Platzhalter für SDK-Tokens wie All, head, left_arm. Aufgelöst wird erst im Service."""

    def __init__(self, name):
        self.name = name

    def __repr__(self):
        return self.name


_TOKEN_NAMES = [
    "All", "default", "head",
    "left_arm", "right_arm", "left_hand", "right_hand",
    "zero_position", "open_right_hand", "open_left_hand",
]
for _n in _TOKEN_NAMES:
    globals()[_n] = _Token(_n)

__all__ = ["Write"] + _TOKEN_NAMES


def __getattr__(name):
    # Unbekannte Tokens bei "from pib_sdk.control import xyz" lazy erzeugen
    if name.startswith("_"):
        raise AttributeError(name)
    tok = _Token(name)
    globals()[name] = tok
    return tok


def _encode(v):
    if isinstance(v, _Token):
        return {"__token__": v.name}
    if isinstance(v, (list, tuple)):
        return [_encode(x) for x in v]
    if isinstance(v, dict):
        return {k: _encode(x) for k, x in v.items()}
    if hasattr(v, "item"):  # numpy-Skalare
        return v.item()
    return v


def _rpc(method, args, kwargs):
    body = json.dumps({
        "method": method,
        "args": _encode(list(args)),
        "kwargs": _encode(dict(kwargs)),
    }).encode()
    req = urllib.request.Request(
        f"{_URL}/call", data=body, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=_TIMEOUT) as resp:
            return json.loads(resp.read())["result"]
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")
        raise RuntimeError(f"pib-sdk service error {e.code}: {detail}") from None
    except urllib.error.URLError as e:
        raise ConnectionError(f"pib-sdk service not reachable at {_URL}: {e.reason}") from None


class Write:
    """Drop-in-Ersatz: host/port werden ignoriert, alle Methoden gehen an den Service."""

    def __init__(self, host=None, port=None, **kwargs):
        logger.debug("pib_sdk shim: forwarding to %s (host=%s ignored)", _URL, host)

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)

        def _call(*args, **kwargs):
            return _rpc(name, args, kwargs)

        return _call

    def close(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False