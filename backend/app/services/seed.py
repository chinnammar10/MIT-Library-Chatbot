import os
import hashlib
from datetime import datetime, timedelta, timezone
import pandas as pd
from sqlalchemy.orm import Session

from app.models import Book, BorrowHistory, Rating, User, Author, Category, EResource

def get_file_path(filename: str) -> str | None:
    paths = [filename, os.path.join("..", filename)]
    for path in paths:
        if os.path.exists(path):
            return path
    return None

def get_or_create_author(db: Session, name: str) -> Author:
    author = db.query(Author).filter(Author.name == name).first()
    if not author:
        author = Author(name=name)
        db.add(author)
        db.flush()
    return author

def get_or_create_category(db: Session, name: str, department: str = "General") -> Category:
    category = db.query(Category).filter(Category.name == name).first()
    if not category:
        category = Category(name=name, department=department)
        db.add(category)
        db.flush()
    return category

def seed_database(db: Session) -> None:
    """Keep startup data initialization credential-free."""
    return None
