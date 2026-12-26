import logging
import re
from time import perf_counter
from uuid import uuid4

from fastapi import Request
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response

REQUEST_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")


async def request_context(request: Request, call_next: RequestResponseEndpoint) -> Response:
    identifiers = request.headers.getlist("X-Request-ID")
    if len(identifiers) == 1 and REQUEST_ID_PATTERN.fullmatch(identifiers[0]):
        request_id = identifiers[0]
    else:
        request_id = str(uuid4())
    request.state.request_id = request_id

    start = perf_counter()
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id

    # Log route templates only. An unmatched URL can contain private values.
    fields = {
        "request_id": request_id,
        "method": request.method,
        "route": getattr(request.scope.get("route"), "path", None),
        "status_code": response.status_code,
        "duration_ms": round((perf_counter() - start) * 1000, 3),
    }
    if hasattr(request.state, "error_type"):
        fields["error_type"] = request.state.error_type
    failed = response.status_code >= 500
    request.app.state.logger.log(
        logging.ERROR if failed else logging.INFO,
        "request_failed" if failed else "request_completed",
        extra={"fields": fields},
    )
    return response
