from fastapi import HTTPException, status


class NotImplementedApiError(HTTPException):
    def __init__(self, detail: str = "이 API는 골격만 준비되어 있으며 아직 구현되지 않았습니다.") -> None:
        super().__init__(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=detail)
