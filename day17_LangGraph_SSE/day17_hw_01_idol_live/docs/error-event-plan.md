# 심화 2 오류 이벤트 설계와 구현 계획 — 사용자 승인

## 변경 전 동작과 목표

변경 전에는 서버가 스트리밍 도중 예외로 끝나면 화면이 연결 종료를 보고 일반적인 중단 메시지를 표시했다. 이번 구현은 명시적인 오류 이벤트를 추가한다.

HTTP 응답 헤더를 보낸 뒤에는 상태 코드를 바꿀 수 있으리라 가정하지 않는다. 스트리밍 시작 후 모델·도구·대화 저장 과정에서 예외가 발생하면 오류 이벤트로 알리고, 화면의 작업 안내와 입력 잠금을 해제한다.

## 방법 비교

| 방법 | 장점 | 고려할 점 |
|---|---|---|
| `error`를 마지막 이벤트로 전송 — 확정 | 성공은 `done`, 실패는 `error`로 분명하게 구분된다. | 화면 수신부에 `error` 처리가 필요하다. |
| `done`에 성공 여부와 오류를 추가 | 종료 이벤트 이름을 하나로 유지한다. | 기존 `done` 형식을 바꾸고, 모든 완료 처리에서 성공 여부를 추가로 검사해야 한다. |
| `error` 뒤 `done`도 전송 | 오류 안내와 종료를 나눌 수 있다. | 실패 뒤 성공 완료로 잘못 표시할 수 있고, 종료 처리가 두 번 필요하다. |

## 확정 이벤트 계약

| 이름 | data | 보내는 때 | 화면 처리 |
|---|---|---|---|
| `error` | `{"code":"stream_failed","message":"응답을 완성하지 못했습니다. 잠시 후 다시 시도해 주세요."}` | SSE 응답 시작 후, 답변 생성 또는 대화 저장 중 예외가 발생했을 때 마지막에 정확히 1회 | 받은 부분 답변은 미완료 상태로 유지하고 오류를 표시한다. 작업 표시를 끝내고 입력을 다시 활성화한다. |

- `code`는 `stream_failed`로 고정한다. `message`는 팬에게 보여 줄 안전한 안내 문구다.
- 정상 완료는 `done`으로, 예외 종료는 `error`로 끝낸다. 한 응답에서 둘을 함께 보내지 않는다.
- `error` 뒤에는 답변·사진·완료 이벤트를 보내지 않는다.
- 모델의 첫 글 조각이 나오기 전에 실패하면 `error`가 첫 이벤트일 수도 있다.
- 인증·아이돌·입력 오류는 기존처럼 SSE 시작 전에 401·404·422 JSON 응답으로 처리한다.
- 사진 한도 초과나 생성 도구가 정상적으로 반환한 실패 안내는 답변과 `done(photo_url: null)`으로 처리한다. 예외 종료와 구분한다.
- 네트워크 자체가 끊겨 `error`를 전달할 수 없는 경우에는 기존의 연결 중단 안내를 사용한다.

### 도구 실행 중 예외 예시

```text
event: status
data: {"tool":"send_photo","message":"사진을 그리고 있습니다"}

event: error
data: {"code":"stream_failed","message":"응답을 완성하지 못했습니다. 잠시 후 다시 시도해 주세요."}

```

### 답변 중 예외 예시

```text
event: token
data: {"text":"다음 일정은 "}

event: error
data: {"code":"stream_failed","message":"응답을 완성하지 못했습니다. 잠시 후 다시 시도해 주세요."}

```

## 저장과 로그

- 답변 생성이 중단된 턴은 팬 메시지·미완성 아이돌 답변을 새 대화 기록으로 저장하지 않는다. 부분 글은 현재 화면의 미완료 초안으로만 유지한다.
- 대화 저장 중 예외가 발생하면 기존 SQLite 트랜잭션으로 두 메시지를 함께 롤백하고 `error`로 종료한다.
- 도구가 이미 저장한 메모나 생성한 사진, 사용한 사진 한도는 별도의 저장 작업이다. 대화 생성 실패가 이 작업까지 자동으로 되돌리는 것은 아니다.
- 오류가 나면 서버 로그에 발생 단계와 예외 종류를 기록한다. 예외 원문·API 키·토큰·팬 메시지·도구 인자를 오류 이벤트나 로그에 넣지 않는다.
- 연결 종료를 실행 실패로 오해해 자동 재전송하지 않는다. 특히 사진 요청을 중복 실행하지 않도록 한다.

## 구현 순서

1. 사용자가 방식을 정하면 `docs/api-spec.md`와 `docs/api-spec.html`에 오류 이벤트 계약과 종료 규칙을 먼저 확정한다.
2. `app/services/chat_service.py`에서 예외를 처리하고 안전한 `error` 이벤트를 만든다. 중단·취소를 일반 생성 실패로 바꾸지 않는다. API 라우터는 이벤트를 SSE로 직렬화한다.
3. `front/api_client.py`에서 `error` 필드를 검증하고 기존 `APIError`로 전달한다. `front/fan.py`의 부분 답변·경고·입력 복구 흐름을 재사용한다.
4. 확인 절차와 예상 이벤트를 `requests.http`에 기록한다. 오류를 강제로 내는 영구 API나 요청 옵션은 추가하지 않는다.
5. 검증 프로세스에서만 Mock 모델·도구·DB 저장 함수를 대체해 오류를 발생시킨다. 검증 후 대체 설정을 제거한다.

## 검증 기준

| 상황 | 예상 결과 |
|---|---|
| 첫 모델 응답 전 예외 | `error` 1회, `done` 없음, 새 대화 미저장 |
| 글 조각 수신 후 예외 | `token` 여러 번 → `error`, 부분 글 표시·입력 복구, 새 대화 미저장 |
| 도구 예외 | `status` → `error`, 대기 표시 종료 |
| DB 저장 예외 | `error`, 팬·아이돌 메시지 모두 롤백 |
| 정상 인사·일정·거절 | 기존 이벤트 순서와 `done` 유지 |
| 사진 한도 초과·처리된 생성 실패 | 사실에 맞는 답변 → `done(photo_url: null)` |
| 요청 전 검증 오류 | 401·404·422 JSON, SSE 이벤트 없음 |
| 연결 끊김 | 완료로 처리하지 않고 기존 중단 안내, 자동 재전송 없음 |

실제 사진은 생성하지 않으며 사진 관련 검증은 Mock 도구와 기존 이미지를 사용한다. 오류 이벤트와 로그에 임의의 민감한 예외 원문이 포함되지 않는지도 확인한다.

## 실행한 검증 결과

| 검증 | 실제 결과 |
|---|---|
| 첫 응답 전 예외 | `error` 1회, `done` 없음, 새 대화 0건 |
| 부분 답변 후 예외 | `token` → `error`, 새 대화 0건 |
| 실제 그래프의 도구 실행 예외 | `status` → `error`, 새 대화 0건 |
| 두 번째 메시지 저장 중 DB 예외 | `token` → `error`, 첫 번째 메시지까지 롤백되어 새 대화 0건 |
| 생성기 닫기·취소 | `GeneratorExit`와 취소를 실패 이벤트로 바꾸지 않고 종료, 새 대화 0건 |
| 오류 로그 | 단계(`generation`·`save`)와 예외 종류 기록. 검증용 민감 문자열이 이벤트와 로그에 포함되지 않음 |
| 실제 HTTP SSE | 첫 응답·부분 응답·도구 예외 모두 200 SSE 안에 예정된 `error` 전송 |
| 요청 전 검증 | 401·404·422 JSON, 에이전트 호출 없음 |
| Streamlit AppTest | 세 오류 모두 경고 표시·입력 복구. 부분 글 유지, 재실행 시 자동 재전송 없음. 오류 후 정상 대화 저장도 확인 |
| 수신부 | 정상 `error`를 `APIError`로 변환. 잘못된 오류 필드는 일반 해석 오류, 네트워크 끊김은 기존 연결 중단 안내 |
| 실제 모델 정상 요청 | 인사·연락처 거절·일정 질문 모두 정상 `done` 종료 |
| 실제 모델 사진 한도 요청 | 예외 이벤트 없이 정확한 한도 안내와 `done(photo_url: null)` |

오류 주입은 검증 프로세스 안의 Mock 에이전트·도구·DB 저장 함수에만 적용했다. 검증용 HTTP 서버와 계정, 모의 한도 자료는 제거했다. 실제 사진은 생성하지 않았으며, 실제 사용자의 한도 자료는 변경하지 않았다.

별도 임시 DB를 사용하는 오류 미리보기 화면에서도 부분 답변과 경고, 입력창 복구를 확인하고 [오류 화면 캡처](../outputs/live-error-mock.png)를 저장했다. 미리보기 API(8020)와 화면(8520)은 검증 후 종료했다. 임시 DB는 자동 승인 검토에서 삭제 명령이 정책상 차단되어 OS 임시 폴더의 `idol_error_preview_vtwkg7ht/preview.db`에 남아 있으며 저장소에는 포함하지 않는다. 실제 앱은 8017번 API와 8517번 화면에서 오류 주입 없이 실행한다.

### 오류 이벤트를 직접 확인하는 간단한 명령

과제 폴더의 PowerShell에서 아래 명령을 실행하면 부분 글 다음에 오류 이벤트가 나오는지 확인할 수 있다. DB는 메모리로 복사해 사용하므로 기존 대화는 변경하지 않는다. 이 명령은 화면 테스트나 실제 API 서버의 오류 유발 옵션이 아니다.

```powershell
@'
import sqlite3
from contextlib import closing
from langchain_core.messages import AIMessageChunk
from app.db.database import connect_database
from app.db.idol_store import get_idol
from app.services.chat_service import stream_answer

class BrokenAgent:
    def stream(self, *args, **kwargs):
        yield {
            "type": "messages", "ns": ("chat:test",),
            "data": (AIMessageChunk(content="부분 답변"), {}),
        }
        raise RuntimeError("검증용 오류")

with closing(connect_database()) as source:
    with closing(sqlite3.connect(":memory:", check_same_thread=False)) as db:
        db.row_factory = sqlite3.Row
        source.backup(db)
        member_id = db.execute("SELECT member_id FROM members LIMIT 1").fetchone()[0]
        events = list(stream_answer(BrokenAgent(), db, member_id, get_idol(db, 4), "안녕"))
        for event, data in events:
            print(event, data)
        assert [event for event, _ in events] == ["token", "error"]
'@ | uv run --no-sync python -
```

예상 결과는 `token`의 부분 답변 뒤 `error(code: stream_failed)`다. `done`은 출력되지 않는다. 서버 로그에는 예외 원문 대신 `stage=generation exception_type=RuntimeError`가 남는다.

## 근거

- [FastAPI SSE](https://fastapi.tiangolo.com/tutorial/server-sent-events/)
- [FastAPI SSE 응답 전송 참고](https://fastapi.tiangolo.com/reference/sse/)
- [Starlette 예외 처리](https://www.starlette.io/exceptions/)
