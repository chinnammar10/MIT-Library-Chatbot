from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str = Field(min_length=6)
    department: str = "CSE"
    semester: int = 1
    interests: list[str] = []


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


class BookBase(BaseModel):
    title: str
    author: str
    isbn: str
    publisher: str = ""
    genre: str
    subject: str
    keywords: list[str] = []
    department: str = "CSE"
    description: str = ""
    total_copies: int = 1
    available_copies: int = 1
    issued_copies: int = 0
    reserved_copies: int = 0


class BookCreate(BookBase):
    pass


class BookOut(BookBase):
    id: int
    popularity_score: float = 0

    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    message: str
    user_id: int | None = None


class RecommendationOut(BaseModel):
    book: BookOut
    score: float
    reason: str


class RatingCreate(BaseModel):
    user_id: int
    book_id: int
    rating: float = Field(ge=1, le=5)
    review: str = ""


class AnalyticsOut(BaseModel):
    most_borrowed: list[dict]
    popular_authors: list[dict]
    active_students: int
    department_usage: list[dict]
    totals: dict


class AuthorOut(BaseModel):
    id: int
    name: str
    book_count: int = 0

    class Config:
        from_attributes = True


class CategoryOut(BaseModel):
    id: int
    name: str
    department: str
    book_count: int = 0

    class Config:
        from_attributes = True


class EResourceOut(BaseModel):
    id: int
    title: str
    publisher: str
    url: str
    subscription_period: str
    contact_person: str
    contact_email: str
    contact_phone: str
    is_perpetual: int

    class Config:
        from_attributes = True

