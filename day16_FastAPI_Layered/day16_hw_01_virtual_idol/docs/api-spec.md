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
