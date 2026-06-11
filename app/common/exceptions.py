from fastapi import HTTPException, status

from app.common.errors import ERROR_MESSAGES, ErrorCode


class AppException(HTTPException):
    def __init__(
        self,
        error_code: ErrorCode,
        detail: str | None = None,
        http_status: int = status.HTTP_400_BAD_REQUEST,
    ):
        self.error_code = error_code
        message = detail or ERROR_MESSAGES.get(error_code, str(error_code))
        super().__init__(status_code=http_status, detail=message)


class NotFoundError(AppException):
    def __init__(self, error_code: ErrorCode, detail: str | None = None):
        super().__init__(error_code=error_code, detail=detail, http_status=status.HTTP_404_NOT_FOUND)


class DuplicateError(AppException):
    def __init__(self, error_code: ErrorCode, detail: str | None = None):
        super().__init__(error_code=error_code, detail=detail, http_status=status.HTTP_409_CONFLICT)


class PermissionDeniedError(AppException):
    def __init__(self, error_code: ErrorCode = ErrorCode.COMMON_PERMISSION_DENIED, detail: str | None = None):
        super().__init__(error_code=error_code, detail=detail, http_status=status.HTTP_403_FORBIDDEN)


class InvalidParamError(AppException):
    def __init__(self, error_code: ErrorCode = ErrorCode.COMMON_INVALID_PARAM, detail: str | None = None):
        super().__init__(error_code=error_code, detail=detail, http_status=status.HTTP_422_UNPROCESSABLE_ENTITY)
