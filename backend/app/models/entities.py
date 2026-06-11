from datetime import datetime, timezone
from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column("user_id", Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    department: Mapped[str] = mapped_column(String(80), default="CSE")
    semester: Mapped[int] = mapped_column(Integer, default=1)
    role: Mapped[str] = mapped_column(String(30), default="student")
    interests: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    borrows: Mapped[list["BorrowHistory"]] = relationship(back_populates="user")
    ratings: Mapped[list["Rating"]] = relationship(back_populates="user")
    favorites: Mapped[list["Favorite"]] = relationship(back_populates="user")
    reservations: Mapped[list["Reservation"]] = relationship(back_populates="user")


class Author(Base):
    __tablename__ = "authors"

    id: Mapped[int] = mapped_column("author_id", Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(160), unique=True, index=True)

    books: Mapped[list["Book"]] = relationship(back_populates="author_relation")


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column("category_id", Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    department: Mapped[str] = mapped_column(String(80), default="General")

    books: Mapped[list["Book"]] = relationship(back_populates="category_relation")


class EResource(Base):
    __tablename__ = "e_resources"

    id: Mapped[int] = mapped_column("eresource_id", Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200), index=True)
    publisher: Mapped[str] = mapped_column(String(120), default="")
    url: Mapped[str] = mapped_column(String(255))
    subscription_period: Mapped[str] = mapped_column(String(100))
    contact_person: Mapped[str] = mapped_column(String(120), default="")
    contact_email: Mapped[str] = mapped_column(String(120), default="")
    contact_phone: Mapped[str] = mapped_column(String(80), default="")
    is_perpetual: Mapped[int] = mapped_column(Integer, default=0) # 0 = subscription, 1 = perpetual


class Book(Base):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column("book_id", Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(180), index=True)
    author_id: Mapped[int | None] = mapped_column(ForeignKey("authors.author_id"), nullable=True)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.category_id"), nullable=True)
    isbn: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    publisher: Mapped[str] = mapped_column(String(120), default="")
    subject: Mapped[str] = mapped_column(String(120), index=True)
    keywords: Mapped[str] = mapped_column(Text, default="")
    department: Mapped[str] = mapped_column(String(80), default="CSE")
    description: Mapped[str] = mapped_column(Text, default="")
    total_copies: Mapped[int] = mapped_column(Integer, default=1)
    available_copies: Mapped[int] = mapped_column(Integer, default=1)
    issued_copies: Mapped[int] = mapped_column(Integer, default=0)
    reserved_copies: Mapped[int] = mapped_column(Integer, default=0)
    popularity_score: Mapped[float] = mapped_column(Float, default=0.0)

    author_relation: Mapped[Author | None] = relationship(back_populates="books")
    category_relation: Mapped[Category | None] = relationship(back_populates="books")

    @property
    def author(self) -> str:
        return self.author_relation.name if self.author_relation else ""

    @property
    def genre(self) -> str:
        return self.category_relation.name if self.category_relation else ""


    borrows: Mapped[list["BorrowHistory"]] = relationship(back_populates="book")
    ratings: Mapped[list["Rating"]] = relationship(back_populates="book")
    reservations: Mapped[list["Reservation"]] = relationship(back_populates="book")


class BorrowHistory(Base):
    __tablename__ = "borrow_history"

    id: Mapped[int] = mapped_column("borrow_id", Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    book_id: Mapped[int] = mapped_column(ForeignKey("books.book_id"))
    issue_date: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    return_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    user: Mapped[User] = relationship(back_populates="borrows")
    book: Mapped[Book] = relationship(back_populates="borrows")


class Rating(Base):
    __tablename__ = "ratings"

    id: Mapped[int] = mapped_column("rating_id", Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    book_id: Mapped[int] = mapped_column(ForeignKey("books.book_id"))
    rating: Mapped[float] = mapped_column(Float)
    review: Mapped[str] = mapped_column(Text, default="")

    user: Mapped[User] = relationship(back_populates="ratings")
    book: Mapped[Book] = relationship(back_populates="ratings")


class Recommendation(Base):
    __tablename__ = "recommendations"

    id: Mapped[int] = mapped_column("recommendation_id", Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    book_id: Mapped[int] = mapped_column(ForeignKey("books.book_id"))
    score: Mapped[float] = mapped_column(Float)
    reason: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))


class Favorite(Base):
    __tablename__ = "favorites"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    book_id: Mapped[int] = mapped_column(ForeignKey("books.book_id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    user: Mapped[User] = relationship(back_populates="favorites")


class Reservation(Base):
    __tablename__ = "reservations"

    id: Mapped[int] = mapped_column("reservation_id", Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    book_id: Mapped[int] = mapped_column(ForeignKey("books.book_id"))
    status: Mapped[str] = mapped_column(String(30), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    user: Mapped[User] = relationship(back_populates="reservations")
    book: Mapped[Book] = relationship(back_populates="reservations")
