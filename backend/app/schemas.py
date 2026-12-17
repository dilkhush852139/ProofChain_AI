from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class CaseIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    domain: str = "employment"
    description: str = ""


class ReviewIn(BaseModel):
    comments: str = Field(min_length=1)
    decision: str  # verified | needs_more_information | rejected_as_suspicious
