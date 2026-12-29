import os
import json
from collections.abc import Iterator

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


def stream_message(idol_number: int, message: str, token: str) -> Iterator[tuple[str, dict]]:
    headers = {"Authorization": f"Bearer {token}", "Accept": "text/event-stream"}
    try:
        with httpx.Client(base_url=API_BASE_URL, timeout=httpx.Timeout(240, connect=5)) as client:
            with client.stream(
                "POST", f"/idols/{idol_number}/messages/stream",
                headers=headers, json={"message": message},
            ) as response:
                if response.status_code != 200:
                    response.read()
                    detail = response.json().get("detail", "요청을 처리하지 못했습니다.")
                    if isinstance(detail, list):
                        detail = ", ".join(item.get("msg", "입력 오류") for item in detail)
                    raise APIError(response.status_code, str(detail))
                if not response.headers.get("content-type", "").startswith("text/event-stream"):
                    raise APIError(None, "실시간 응답 형식이 아닙니다. API 서버를 확인해 주세요.")
                event, lines = "", []
                for line in response.iter_lines():
                    if line.startswith(":"):
                        continue
                    if line:
                        field, _, value = line.partition(":")
                        value = value[1:] if value.startswith(" ") else value
                        if field == "event":
                            event = value
                        elif field == "data":
                            lines.append(value)
                        continue
                    if lines:
                        data = json.loads("\n".join(lines))
                        if not isinstance(data, dict):
                            raise ValueError("이벤트 내용이 객체가 아닙니다")
                        if event == "status":
                            valid = isinstance(data.get("message"), str) and isinstance(data.get("tool"), str)
                        elif event == "token":
                            valid = isinstance(data.get("text"), str) and bool(data["text"])
                        elif event == "error":
                            if (
                                data.get("code") == "stream_failed"
                                and isinstance(data.get("message"), str)
                                and data["message"]
                            ):
                                raise APIError(None, data["message"])
                            raise ValueError("오류 이벤트 필드 형식 오류")
                        elif event == "done":
                            valid = "photo_url" in data and (data["photo_url"] is None or isinstance(data["photo_url"], str))
                        else:
                            raise ValueError("알 수 없는 이벤트")
                        if not valid:
                            raise ValueError("이벤트 필드 형식 오류")
                        yield event, data
                        if event == "done":
                            return
                    event, lines = "", []
    except httpx.RequestError as error:
        raise APIError(None, "응답 연결이 중단되었습니다. 대화 기록을 확인해 주세요.") from error
    except (ValueError, KeyError) as error:
        raise APIError(None, "실시간 응답을 해석하지 못했습니다.") from error
    raise APIError(None, "완료 신호 없이 응답이 끝났습니다. 대화 기록을 확인해 주세요.")
