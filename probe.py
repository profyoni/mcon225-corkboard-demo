# A temporary probe: which proxy headers reach the application, without printing any address.
import ipaddress
import json


def kind(text, real):
    text = text.strip()
    try:
        ip = ipaddress.ip_address(text)
    except ValueError:
        return "not an address"
    if text == real:
        return "the visitor"
    return "private" if ip.is_private else "public, not the visitor"


def app(environ, start_response):
    real = environ.get("HTTP_CF_CONNECTING_IP", "")
    out = {"REMOTE_ADDR": kind(environ.get("REMOTE_ADDR", ""), real)}
    xff = environ.get("HTTP_X_FORWARDED_FOR")
    out["X-Forwarded-For"] = None if xff is None else [kind(part, real) for part in xff.split(",")]
    for name in ("X_FORWARDED_PROTO", "X_FORWARDED_PORT", "FORWARDED"):
        out[name] = environ.get("HTTP_" + name)
    out["has X-Forwarded-Host"] = "HTTP_X_FORWARDED_HOST" in environ
    out["has True-Client-IP"] = "HTTP_TRUE_CLIENT_IP" in environ
    out["has CF-Connecting-IP"] = bool(real)
    out["names"] = sorted(k[5:] for k in environ if k.startswith("HTTP_") and k[5:] not in ("COOKIE", "AUTHORIZATION"))
    body = json.dumps(out, indent=1).encode()
    start_response("200 OK", [("Content-Type", "application/json"), ("Content-Length", str(len(body)))])
    return [body]
