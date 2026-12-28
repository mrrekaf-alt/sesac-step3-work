from pydantic import BaseModel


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
