# 버추얼 아이돌 챗봇 API 최종 명세

## 공통 규칙

- 날짜와 시각은 ISO 8601 형식으로 보냅니다. 일정 조회의 `month`는 `YYYY-MM` 형식입니다.
- 로그인 후 받는 토큰은 로그인한 기능의 요청 헤더에 `Authorization: Bearer {access_token}`으로 보냅니다.
- 비밀번호는 응답에 포함하지 않습니다. 가입 회원의 역할은 `fan`이고, 매니저 계정은 서버 시작 시 아이디 `manager`, 비밀번호 `manager1234`로 생성합니다.
- 오류 응답은 상태 코드와 설명을 담습니다. 토큰 오류는 401, 권한 부족은 403, 없는 항목은 404, 중복은 409, 비었거나 형식이 맞지 않는 값은 422입니다.
- 다른 팬의 메모를 지우려는 요청은 메모가 없는 경우와 똑같이 404를 반환합니다.

## 아이돌·일정 조회 (`app/api/idols.py`)

| 메서드 | 주소 | 하는 일 | 쓰는 사람 | 요청 | 응답 | 상태 코드와 돌려주는 때 |
|---|---|---|---|---|---|---|
| GET | `/idols` | 아이돌 목록 보기 | 누구나 | 없음 | `200`: `{"idols":[{"idol_number":4,"name":"민수","image_url":"/profiles/my_idol.png"}]}` | 200 목록 반환 |
| GET | `/idols/{idol_number}` | 아이돌 프로필과 사진 주소 보기 | 누구나 | 경로: `idol_number` 정수 | `200`: `{"idol_number":4,"name":"민수","age":30,"personality":"소심하고 낯을 가린다","speaking_style":"차갑고 냉정한 짧은 말투","world":"미래 도시에서 활동하는 작곡가","look":"검은색 찰랑머리, 흰색 니트, 은목걸이","likes":["초콜릿"],"catchphrase":"무표정","image_url":"/profiles/my_idol.png"}` | 200 프로필 반환; 404 아이돌이 없음 |
| GET | `/idols/{idol_number}/schedules` | 아이돌 일정 목록 보기 | 누구나 | 경로: `idol_number` 정수; 쿼리(선택): `month=YYYY-MM` | `200`: `{"schedules":[{"schedule_number":4,"title":"온라인 팬미팅","kind":"팬미팅","starts_at":"2027-01-09T19:00"}]}` | 200 일정 반환; 404 아이돌이 없음; 422 `month` 형식 오류 |

## 회원·로그인 (`app/api/auth.py`)

| 메서드 | 주소 | 하는 일 | 쓰는 사람 | 요청 | 응답 | 상태 코드와 돌려주는 때 |
|---|---|---|---|---|---|---|
| POST | `/auth/signup` | 팬 회원 가입 | 누구나 | JSON: `{"username":"miso","password":"secret123","nickname":"미소"}` | `201`: `{"member_id":12,"username":"miso","nickname":"미소","role":"fan"}` | 201 가입 성공; 409 아이디 중복; 422 아이디·비밀번호·닉네임이 비었거나 공백뿐임 |
| POST | `/auth/login` | 로그인하고 토큰 받기 | 누구나 | JSON: `{"username":"miso","password":"secret123"}` | `200`: `{"access_token":"발급된 토큰","token_type":"bearer"}` | 200 로그인 성공; 401 아이디 또는 비밀번호 오류 |
| GET | `/members/me` | 내 닉네임과 역할 보기 | 로그인한 회원 | 헤더: `Authorization: Bearer {access_token}` | `200`: `{"username":"miso","nickname":"미소","role":"fan"}` | 200 회원 정보 반환; 401 토큰이 없거나 틀리거나 만료됨 |

## 팬 대화·메모 (`app/api/fan.py`)

| 메서드 | 주소 | 하는 일 | 쓰는 사람 | 요청 | 응답 | 상태 코드와 돌려주는 때 |
|---|---|---|---|---|---|---|
| POST | `/idols/{idol_number}/messages` | 아이돌에게 말을 보내고 답과 사진 주소 받기 | 로그인한 회원 | 헤더: `Authorization: Bearer {access_token}`; 경로: `idol_number` 정수; JSON: `{"message":"다음 라이브 언제야?"}` | `200`: `{"reply":"다음 라이브는 1월 20일이야.","photo_url":null}` | 200 답과 사진 주소 반환(사진이 없으면 `null`); 401 토큰 오류; 404 아이돌이 없음; 422 말이 비었거나 공백뿐임 |
| GET | `/idols/{idol_number}/messages` | 해당 아이돌과의 대화와 받은 사진 보기 | 로그인한 회원 | 헤더: `Authorization: Bearer {access_token}`; 경로: `idol_number` 정수 | `200`: `{"messages":[{"speaker":"fan","content":"사진 보내 줘","photo_url":null,"created_at":"2027-01-01T12:00:00"},{"speaker":"idol","content":"여기 있어.","photo_url":"/photos/random-name.png","created_at":"2027-01-01T12:00:04"}]}` | 200 본인과 해당 아이돌의 대화 반환; 401 토큰 오류; 404 아이돌이 없음 |
| GET | `/idols/{idol_number}/memories` | 아이돌이 나에 대해 남긴 메모 보기 | 로그인한 회원 | 헤더: `Authorization: Bearer {access_token}`; 경로: `idol_number` 정수 | `200`: `{"memories":[{"memory_id":7,"content":"다음 주에 면접이 있다","created_at":"2027-01-01T12:00:00"}]}` | 200 본인과 해당 아이돌의 메모 반환; 401 토큰 오류; 404 아이돌이 없음 |
| DELETE | `/idols/{idol_number}/memories/{memory_id}` | 내 메모 지우기 | 로그인한 회원 | 헤더: `Authorization: Bearer {access_token}`; 경로: `idol_number`, `memory_id` 정수 | `204`: 응답 본문 없음 | 204 삭제 성공; 401 토큰 오류; 404 아이돌이나 메모가 없거나 다른 팬의 메모임 |

## 매니저 일정 (`app/api/manager.py`)

| 메서드 | 주소 | 하는 일 | 쓰는 사람 | 요청 | 응답 | 상태 코드와 돌려주는 때 |
|---|---|---|---|---|---|---|
| POST | `/manager/schedules` | 아이돌 일정 등록하기 | 매니저 | 헤더: `Authorization: Bearer {manager_access_token}`; JSON: `{"idol_number":4,"title":"민수의 라이브","kind":"라이브 방송","starts_at":"2027-02-01T20:00"}` | `201`: `{"schedule_number":9,"idol_number":4,"title":"민수의 라이브","kind":"라이브 방송","starts_at":"2027-02-01T20:00"}` | 201 등록 성공; 401 토큰 오류; 403 매니저가 아님; 404 아이돌이 없음; 409 같은 아이돌의 같은 시각에 일정이 이미 있음; 422 필수 값이 비었거나 `starts_at` 형식 오류 |

## 실시간 대화 SSE (`app/api/fan.py`)

17일차 1단계에서 HTML 명세를 검토한 뒤 확정한 내용입니다.

### API

| 메서드 | 주소 | 하는 일 | 쓰는 사람 | 요청 | 응답 | 상태 코드와 돌려주는 때 |
|---|---|---|---|---|---|---|
| POST | `/idols/{idol_number}/messages/stream` | 아이돌에게 말을 보내고 답을 실시간으로 받기 | 로그인한 회원 | 헤더: `Authorization: Bearer {access_token}`, `Content-Type: application/json`, `Accept: text/event-stream`; 경로: `idol_number` 정수; JSON: `{"message":"다음 라이브 언제야?"}` | `200`: `text/event-stream; charset=utf-8`, 아래의 `status`·`token`·`done` 이벤트 | 200 실시간 응답 시작; 401 토큰이 없거나 틀리거나 만료됨; 404 아이돌이 없음; 422 말이 비었거나 공백뿐이거나 요청 값의 형식 오류 |

### 이벤트

`event`는 이벤트 이름이고 `data`는 JSON 객체입니다. 이벤트 사이에는 빈 줄이 있습니다.

| 이름 (`event`) | 내용 (`data`)과 형식 | 보내는 때·횟수 | 화면이 할 일 |
|---|---|---|---|
| `status` | `{"tool":"send_photo","message":"사진을 그리고 있습니다"}`. `tool`·`message`는 문자열 | 도구 실행을 시작하기 직전에 한 번씩. 도구를 쓰지 않으면 0회, 여러 도구를 쓰면 여러 번 | 현재 작업 안내를 갱신하고 답변 글에는 붙이지 않음 |
| `token` | `{"text":"보냈어."}`. `text`는 비어 있지 않은 문자열 | 팬에게 보여 줄 답변 글 조각이 나올 때마다 | 받은 순서대로 기존 답변 뒤에 붙임. 임의의 공백이나 줄바꿈을 더하지 않음 |
| `done` | `{"photo_url":"/photos/random-name.png"}` 또는 `{"photo_url":null}`. `photo_url`은 문자열 또는 `null` | 정상 완료 시, 전체 답변과 사진 주소를 대화 기록에 저장한 뒤 마지막에 정확히 1회 | 작업 안내를 종료하고, URL이 있으면 API 서버 주소와 합쳐 사진을 표시한 뒤 응답 읽기를 끝냄 |
| `error` | `{"code":"stream_failed","message":"응답을 완성하지 못했습니다. 잠시 후 다시 시도해 주세요."}`. `code`는 `stream_failed`로 고정, `message`는 안전한 안내 문자열 | SSE 시작 후 생성·대화 저장 중 예외 시 마지막에 정확히 1회 | 부분 답변을 미완료로 유지하고 오류 표시·대기 종료·입력 복구 |

- `token`의 글 조각 크기는 한 글자·한 단어로 고정하지 않습니다. 모든 조각을 순서대로 합치면 저장된 아이돌 답변이 됩니다.
- 도구 인자, 도구 결과 원문, 내부 메시지는 답변 글로 보내지 않습니다.
- 실제 실행 순서대로 안내와 글을 보냅니다. 도구가 여러 개면 `status`와 `token`이 번갈아 올 수 있습니다.
- 정상 완료의 마지막 이벤트는 `done`이며, 그 뒤에는 이벤트가 없습니다. 최종 글 전체를 `done`에 중복해서 넣지 않습니다.
- 사진이 없으면 `photo_url`은 반드시 `null`입니다. 사진 주소는 답변 글에 섞지 않고 `done`으로 전달합니다.

### 도구별 작업 안내

| `tool` | `message` |
|---|---|
| `find_upcoming_schedules` | 일정을 찾고 있습니다 |
| `remember_fan_detail` | 이야기를 기억하고 있습니다 |
| `send_photo` | 사진을 그리고 있습니다 |
| `send_autograph` | 사인 이미지를 준비하고 있습니다 |

사인 요청은 `classify → autograph` 전용 경로에서 고정 파일을 반환합니다. 현재 민수의 파일은 `/profiles/4_autograph.png`이며, 반복 요청에도 같은 파일을 사용합니다. 사인 전송은 모델·사진 생성기를 호출하지 않고 하루 사진 세 장 한도에도 포함하지 않습니다. JSON 대화 API도 같은 주소를 `photo_url`에 반환하며, 기존 대화 보기에서도 이미지를 다시 표시합니다.

### 요청 검증과 상태 코드

요청 본문, 로그인, 아이돌 존재 여부는 SSE 응답을 열기 전에 확인합니다. 아래 오류에서는 SSE 이벤트와 에이전트·도구 호출을 시작하지 않습니다. 여러 입력이 동시에 잘못된 경우의 오류 우선순위는 정하지 않습니다.

| 상태 코드 | 조건 | 응답 형식 |
|---|---|---|
| 200 | 요청 검증에 성공해 실시간 응답을 시작함 | `text/event-stream` |
| 401 | 토큰이 없거나 틀리거나 만료됨 | `application/json`, 기존 인증 오류의 `detail` |
| 404 | 해당 번호의 아이돌이 없음 | `application/json`, `{"detail":"아이돌을 찾을 수 없습니다."}` |
| 422 | 말이 비었거나 공백뿐이거나 요청 값의 형식이 틀림 | `application/json`, 기존 입력 검증 오류의 `detail` 목록 |

### 요청별 이벤트 순서 예시

실제 답변과 글 조각 크기는 달라질 수 있습니다. 일정은 DB 조회 결과로만 답하며, 아래 날짜는 복사된 연말 작곡 라이브를 사용한 예시입니다.

#### 인사: `{"message":"민수야 안녕"}`

도구를 쓰지 않는 경우: `token → done`

```text
event: token
data: {"text":"안녕."}

event: done
data: {"photo_url":null}

```

#### 일정 질문: `{"message":"다음 라이브 언제야?"}`

일정 도구를 쓰는 경우: `status → token → token → done`

```text
event: status
data: {"tool":"find_upcoming_schedules","message":"일정을 찾고 있습니다"}

event: token
data: {"text":"다음 라이브는 "}

event: token
data: {"text":"12월 30일 밤 8시야."}

event: done
data: {"photo_url":null}

```

#### 사진 부탁: `{"message":"밤 작업실에서 초콜릿을 들고 작곡하는 사진 보내 줘"}`

사진 도구를 쓰는 경우: `status → 사진 생성 대기 → token → done(사진 URL)`

사진 생성 대기는 설명용이며 별도 이벤트가 아닙니다. `status`가 전달된 후 사진을 생성합니다.

```text
event: status
data: {"tool":"send_photo","message":"사진을 그리고 있습니다"}

event: token
data: {"text":"보냈어."}

event: done
data: {"photo_url":"/photos/random-name.png"}

```

#### 사인 부탁: `{"message":"사인해줘"}`

`사인해 줘`, `싸인해 줘`, `서명 부탁해`도 같은 고정 이미지 요청으로 처리합니다. 일반 사진 한도를 소진해도 받을 수 있습니다.

```text
event: status
data: {"tool":"send_autograph","message":"사인 이미지를 준비하고 있습니다"}

event: token
data: {"text":"사인 보냈어."}

event: done
data: {"photo_url":"/profiles/4_autograph.png"}

```

사인 파일이 준비되지 않은 아이돌은 준비되지 않았다는 안내와 `done(photo_url: null)`을 반환합니다. 새 사인을 생성하거나 일반 사진 한도를 차감하지 않습니다.

### 연결과 예외 처리

- 정상 완료 시 팬과 아이돌별로 대화와 사진 URL을 저장하고 `done`을 보낸 뒤 연결을 닫습니다.
- 이벤트를 보낸 뒤에는 HTTP 상태 코드를 바꿀 수 없습니다. 연결이 끊기거나 생성이 실패해 `done`이 오지 않으면 화면은 완료로 처리하지 않습니다. 심화 2에서 확정한 `error` 이벤트로 실패를 알립니다. 정상 종료인 `done`과 함께 보내지 않습니다.
- 정상 완료 전에 요청이 끊기면 대화·사진이 저장되지 않을 수 있습니다. 자동 재전송과 중단 지점부터 이어 받기는 이번 명세에 포함하지 않습니다.
- 사진은 기존 하루 한도와 금지 요청 규칙을 따릅니다. 한도나 생성 실패로 사진을 받지 못하면 그 사실을 글로 알리고 `done`의 `photo_url`은 `null`입니다.
- 서버의 연결 유지용 주석 줄(`:`로 시작)은 화면용 이벤트가 아니므로 무시합니다.
- 한 팬의 사진 작업 때문에 다른 팬의 대화가 멈추지 않아야 합니다. 동시 요청 검증은 3단계에서 합니다.

### 설계 근거

- 기존 메시지 주소 아래 `/stream`을 두어 같은 대화의 실시간 응답임을 나타냅니다. 메시지 전송과 대화 저장을 하는 요청이므로 POST와 기존 요청 본문·Bearer 인증을 사용합니다.
- `status`·`token`·`done`을 나누어 안내 표시, 답변 이어 붙이기, 완료 처리가 이벤트 이름과 대응하도록 합니다.
- 참고: [FastAPI SSE 문서](https://fastapi.tiangolo.com/tutorial/server-sent-events/), [ServerSentEvent 참고 문서](https://fastapi.tiangolo.com/reference/sse/). 저장소의 FastAPI 0.168.3에서 `fastapi.sse` 제공을 확인했습니다.

### 심화 2 오류 이벤트 — 확정

- 정상 완료의 마지막 이벤트는 `done`, 예외 종료의 마지막 이벤트는 `error`다. 한 응답에서 둘을 함께 보내지 않으며, 종료 이벤트 뒤에는 다른 이벤트가 없다.
- 첫 모델 글 조각 전에 실패하면 `error`가 첫 이벤트일 수 있다. HTTP 응답을 시작한 뒤에는 상태 코드를 바꾸지 않는다. 요청 검증은 기존대로 SSE 시작 전 401·404·422 JSON 응답이다.
- `error`의 내용은 `{"code":"stream_failed","message":"응답을 완성하지 못했습니다. 잠시 후 다시 시도해 주세요."}`로 고정한다. 예외 원문·키·토큰·팬 메시지·도구 인자는 보내지 않는다.
- 생성이 중단된 턴의 팬 메시지와 미완성 답변은 새 대화로 저장하지 않는다. 대화 저장 예외는 트랜잭션으로 두 메시지를 함께 롤백한다.
- 도구가 별도로 저장한 메모·사진·사진 한도 변경은 대화 생성 실패로 자동 취소되지 않는다.
- 서버 로그에는 발생 단계와 예외 종류만 기록한다. 예외 원문이나 민감한 입력은 기록하지 않는다.
- 화면은 부분 글과 오류 안내를 남기고 대기 표시를 끝내며 입력을 다시 활성화한다. 자동 재전송은 하지 않는다.
- 사진 한도 초과·도구가 정상 반환한 생성 실패 안내는 `token` → `done(photo_url: null)`으로 처리한다. 예외 종료와 구분한다.
- 연결 자체가 끊겨 오류 이벤트를 받지 못하면 기존 연결 중단 안내를 사용한다. 서버 실행 중단·취소를 일반 생성 오류로 바꾸지 않는다.

도구 실행 예외의 예시:

```text
event: status
data: {"tool":"send_photo","message":"사진을 그리고 있습니다"}

event: error
data: {"code":"stream_failed","message":"응답을 완성하지 못했습니다. 잠시 후 다시 시도해 주세요."}

```

글을 보내던 중 예외의 예시:

```text
event: token
data: {"text":"다음 일정은 "}

event: error
data: {"code":"stream_failed","message":"응답을 완성하지 못했습니다. 잠시 후 다시 시도해 주세요."}

```
