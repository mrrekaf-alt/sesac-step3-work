import os

import httpx


API_BASE_URL = os.environ.get("IDOL_API_URL", "http://127.0.0.1:8000").rstrip("/")


class APIError(Exception):
    def __init__(self, status_code: int | None, message: str) -> None:
        self.status_code = status_code
        self.message = message
        super().__init__(message)


def request(
    method: str,
    path: str,
    *,
    token: str | None = None,
    json: dict | None = None,
    timeout: float = 10.0,
) -> dict | None:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        with httpx.Client(base_url=API_BASE_URL, timeout=timeout) as client:
            response = client.request(method, path, headers=headers, json=json)
    except httpx.RequestError as error:
        raise APIError(None, "API 서버에 연결할 수 없습니다.") from error

    if response.status_code >= 400:
        try:
            detail = response.json().get("detail", "요청을 처리하지 못했습니다.")
        except ValueError:
            detail = "요청을 처리하지 못했습니다."
        if isinstance(detail, list):
            detail = ", ".join(item.get("msg", "입력 오류") for item in detail)
        raise APIError(response.status_code, str(detail))

    if response.status_code == 204:
        return None
    return response.json()


def media_url(path: str | None) -> str | None:
    if path is None or not path.startswith(("/profiles/", "/photos/")):
        return None
    return f"{API_BASE_URL}{path}"
