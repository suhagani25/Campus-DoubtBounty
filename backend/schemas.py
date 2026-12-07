import re
from typing import Optional
from pydantic import BaseModel, Field, field_validator

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    email: str
    password: str = Field(..., min_length=8)
    campus_id: int

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        v = v.strip().lower()
        if not EMAIL_REGEX.match(v):
            raise ValueError("Invalid email address")
        return v


class LoginRequest(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class CampusCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    location: Optional[str] = Field(default=None, max_length=150)


class SubjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    slug: str = Field(..., min_length=1, max_length=100)

    @field_validator("slug")
    @classmethod
    def normalize_slug(cls, v: str) -> str:
        return v.strip().lower()


class SubjectStatusUpdate(BaseModel):
    is_active: bool


class DoubtCreate(BaseModel):
    subject_id: int
    title: str = Field(..., min_length=10, max_length=150)
    description: str = Field(..., min_length=20, max_length=3000)
    what_i_tried: str = Field(..., min_length=20, max_length=2000)
    bounty_points: int = Field(..., ge=1, le=10)


class AnswerCreate(BaseModel):
    body: str = Field(..., min_length=20, max_length=4000)


class AnswerUpdate(BaseModel):
    body: str = Field(..., min_length=20, max_length=4000)


class ReportCreate(BaseModel):
    target_type: str = Field(..., pattern="^(doubt|answer)$")
    target_id: int
    reason: str = Field(..., min_length=3, max_length=1000)


class ReportResolve(BaseModel):
    resolution: str = Field(..., pattern="^(hide|restore|dismiss)$")


class NotificationsRead(BaseModel):
    notification_ids: list[int]


class DigestGenerateRequest(BaseModel):
    week: Optional[str] = None
    campus_id: Optional[int] = None
