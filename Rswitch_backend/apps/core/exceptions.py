import logging

from rest_framework.views import exception_handler

logger = logging.getLogger("rdip")

# Maps to the SRS Section 20.1 user-facing error copy. DRF already picks the
# right HTTP status; this only normalizes the response envelope and logs
# server-side errors so the technical team gets notified (REQ error 500).
_USER_FACING_MESSAGES = {
    400: "The request could not be understood. Please check your input and try again.",
    401: "You must be logged in to access this page.",
    403: "You do not have permission to perform this action.",
    404: "The requested record could not be found.",
    409: "This record already exists or conflicts with an existing entry.",
    413: "The uploaded file exceeds the 50 MB maximum size.",
    422: "The file did not pass validation. See the error report below.",
    429: "Too many requests. Please wait a moment before trying again.",
    500: "Something went wrong on our end. The technical team has been notified.",
    503: "The service is temporarily unavailable. Please try again in a few minutes.",
}


def rdip_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is None:
        logger.exception("Unhandled exception in %s", context.get("view"))
        return response

    if response.status_code >= 500:
        logger.error("Server error: %s", exc, exc_info=True)

    response.data = {
        "detail": _USER_FACING_MESSAGES.get(response.status_code),
        "errors": response.data,
    }
    return response
