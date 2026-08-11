class AppException(Exception):
    """Base exception for application-specific errors."""

    def __init__(
        self,
        message: str,
        status_code: int = 500,
        code: str = "INTERNAL_SERVER_ERROR",
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.code = code

        super().__init__(message)