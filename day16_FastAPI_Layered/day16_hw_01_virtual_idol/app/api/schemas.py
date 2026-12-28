from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class IdolSummary(BaseModel):
    idol_number: int
    name: str
    image_url: str


class IdolListResponse(BaseModel):
    idols: list[IdolSummary]


class IdolProfileResponse(IdolSummary):
    age: int
    personality: str
    speaking_style: str
    world: str
    look: str
    likes: list[str]
    catchphrase: str


class ScheduleItem(BaseModel):
    schedule_number: int
    title: str
    kind: str
    starts_at: str


class ScheduleListResponse(BaseModel):
    schedules: list[ScheduleItem]


class SignupRequest(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=128)
    nickname: str = Field(min_length=1, max_length=50)

    @field_validator("username", "password", "nickname")
    @classmethod
    def must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("값은 비어 있거나 공백만 있을 수 없습니다.")
        return value


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("username", "password")
    @classmethod
    def must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("값은 비어 있거나 공백만 있을 수 없습니다.")
        return value


class MemberResponse(BaseModel):
    member_id: int
    username: str
    nickname: str
    role: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class MemoryItem(BaseModel):
    memory_id: int
    content: str
    created_at: str


class MemoryListResponse(BaseModel):
    memories: list[MemoryItem]


class MessageRequest(BaseModel):
    message: str = Field(min_length=1)

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("말은 비어 있거나 공백만 있을 수 없습니다.")
        return value


class ChatResponse(BaseModel):
    reply: str
    photo_url: str | None


class MessageItem(BaseModel):
    speaker: str
    content: str
    photo_url: str | None
    created_at: str


class MessageHistoryResponse(BaseModel):
    messages: list[MessageItem]


class ScheduleCreate(BaseModel):
    idol_number: int = Field(gt=0)
    title: str = Field(min_length=1, max_length=100)
    kind: str = Field(min_length=1, max_length=50)
    starts_at: str

    @field_validator("title", "kind")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("값은 비어 있거나 공백만 있을 수 없습니다.")
        return value

    @field_validator("starts_at")
    @classmethod
    def validate_starts_at(cls, value: str) -> str:
        try:
            parsed = datetime.strptime(value, "%Y-%m-%dT%H:%M")
        except ValueError as error:
            raise ValueError("starts_at은 YYYY-MM-DDTHH:MM 형식이어야 합니다.") from error
        if parsed.strftime("%Y-%m-%dT%H:%M") != value:
            raise ValueError("starts_at은 YYYY-MM-DDTHH:MM 형식이어야 합니다.")
        return value
