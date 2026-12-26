from http import HTTPStatus

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import JSONResponse, Response


def error_response(request: Request, status: int) -> JSONResponse:
    # Only send fixed public text, never exception details or validation inputs.
    if status >= 500:
        code, message = "internal_error", "An internal error occurred."
    elif status == 422:
        code, message = "validation_error", "Invalid request."
    else:
        reason = HTTPStatus(status) if status in HTTPStatus else None
        code = reason.name.lower() if reason else "request_error"
        message = reason.phrase if reason else "Request failed."

    return JSONResponse(
        status_code=status,
        content={
            "error": {
                "code": code,
                "message": message,
                "request_id": request.state.request_id,
                "retryable": status in {429, 502, 503, 504},
            }
        },
    )


async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
    response = error_response(request, exc.status_code)
    for name, value in (exc.headers or {}).items():
        if name.lower() in {"allow", "www-authenticate", "retry-after"}:
            response.headers[name] = value
    return response


async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    return error_response(request, 422)


async def handle_unexpected_errors(
    request: Request, call_next: RequestResponseEndpoint
) -> Response:
    try:
        return await call_next(request)
    except Exception as exc:
        # Avoid forwarding raw exceptions to the server's default traceback logger.
        request.state.error_type = type(exc).__name__
        return error_response(request, 500)
