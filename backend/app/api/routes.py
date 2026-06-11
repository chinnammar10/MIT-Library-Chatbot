from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_, func
from sqlalchemy.orm import Session

from app.api.deps import current_user, require_roles
from app.core.security import create_access_token, hash_password, verify_password
from app.database import get_db
from app.models import Book, Favorite, Rating, User, Author, Category, EResource
from app.schemas import BookCreate, ChatRequest, LoginRequest, RatingCreate, UserCreate, AuthorOut, CategoryOut, EResourceOut
from app.services.llm import generate_chat_response
from app.services.rag import project_documents_status
from app.services.recommender import analytics, recommend_books, search_books, serialize_book

router = APIRouter()


def _get_or_create_author(db: Session, name: str) -> Author:
    author = db.query(Author).filter(Author.name == name).first()
    if not author:
        author = Author(name=name)
        db.add(author)
        db.flush()
    return author


def _get_or_create_category(db: Session, name: str, department: str = "General") -> Category:
    category = db.query(Category).filter(Category.name == name).first()
    if not category:
        category = Category(name=name, department=department)
        db.add(category)
        db.flush()
    return category


def user_payload(user: User) -> dict:
    is_student = user.role == "student"
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "department": user.department if is_student else "",
        "semester": user.semester if is_student else 0,
        "role": user.role,
        "interests": [item.strip() for item in user.interests.split(",") if item.strip()],
    }


@router.post("/auth/register")
def register(payload: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    is_student = payload.role == "student"
    user = User(
        name=payload.name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        department=payload.department.strip() if is_student and payload.department else "General",
        semester=payload.semester if is_student and payload.semester is not None else 0,
        role=payload.role,
        interests="",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"access_token": create_access_token(user.email), "token_type": "bearer", "user": user_payload(user)}


@router.post("/auth/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if user.role != payload.role:
        raise HTTPException(status_code=403, detail="The selected role does not match this account")
    return {"access_token": create_access_token(user.email), "token_type": "bearer", "user": user_payload(user)}


@router.get("/me")
def me(user: User = Depends(current_user)):
    return user_payload(user)


@router.get("/books")
def list_books(
    q: str = "",
    author_id: int | None = None,
    category_id: int | None = None,
    page: int = 1,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    offset = (page - 1) * limit
    query = db.query(Book)
    if q:
        like = f"%{q}%"
        query = query.outerjoin(Author, Book.author_id == Author.id).outerjoin(Category, Book.category_id == Category.id).filter(
            or_(
                Book.title.ilike(like),
                Author.name.ilike(like),
                Book.subject.ilike(like),
                Category.name.ilike(like),
                Book.keywords.ilike(like),
                Book.isbn.ilike(like),
                Book.department.ilike(like),
            )
        )
    if author_id is not None:
        query = query.filter(Book.author_id == author_id)
    if category_id is not None:
        query = query.filter(Book.category_id == category_id)
        
    books = query.order_by(Book.popularity_score.desc()).offset(offset).limit(limit).all()
    return [serialize_book(book) for book in books]


@router.get("/books/{book_id}")
def get_book(book_id: int, db: Session = Depends(get_db)):
    book = db.get(Book, book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return serialize_book(book)


@router.post("/books")
def create_book(payload: BookCreate, db: Session = Depends(get_db), _: User = Depends(require_roles("librarian", "admin"))):
    author_obj = _get_or_create_author(db, payload.author)
    category_obj = _get_or_create_category(db, payload.genre, payload.department)
    book = Book(
        title=payload.title,
        isbn=payload.isbn,
        publisher=payload.publisher,
        subject=payload.subject,
        keywords=", ".join(payload.keywords),
        department=payload.department,
        description=payload.description,
        total_copies=payload.total_copies,
        available_copies=payload.available_copies,
        issued_copies=payload.issued_copies,
        reserved_copies=payload.reserved_copies,
        author_id=author_obj.id,
        category_id=category_obj.id
    )
    db.add(book)
    db.commit()
    db.refresh(book)
    return serialize_book(book)


@router.put("/books/{book_id}")
def update_book(book_id: int, payload: BookCreate, db: Session = Depends(get_db), _: User = Depends(require_roles("librarian", "admin"))):
    book = db.get(Book, book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
        
    author_obj = _get_or_create_author(db, payload.author)
    category_obj = _get_or_create_category(db, payload.genre, payload.department)
    
    book.title = payload.title
    book.isbn = payload.isbn
    book.publisher = payload.publisher
    book.subject = payload.subject
    book.keywords = ", ".join(payload.keywords)
    book.department = payload.department
    book.description = payload.description
    book.total_copies = payload.total_copies
    book.available_copies = payload.available_copies
    book.issued_copies = payload.issued_copies
    book.reserved_copies = payload.reserved_copies
    book.author_id = author_obj.id
    book.category_id = category_obj.id
    
    db.commit()
    db.refresh(book)
    return serialize_book(book)


@router.delete("/books/{book_id}")
def delete_book(book_id: int, db: Session = Depends(get_db), _: User = Depends(require_roles("librarian", "admin"))):
    book = db.get(Book, book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    db.delete(book)
    db.commit()
    return {"deleted": True}


@router.get("/recommendations/{user_id}")
def recommendations(user_id: int, q: str = "", db: Session = Depends(get_db), _: User = Depends(current_user)):
    return [
        {"book": serialize_book(item["book"]), "score": item["score"], "reason": item["reason"]}
        for item in recommend_books(db, user_id, q, 10)
    ]


@router.post("/chat")
def chat(payload: ChatRequest, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return generate_chat_response(db, payload.message, user)


@router.post("/ratings")
def rate_book(payload: RatingCreate, db: Session = Depends(get_db), _: User = Depends(current_user)):
    rating = Rating(**payload.model_dump())
    db.add(rating)
    db.commit()
    return {"saved": True}


@router.get("/ratings")
def ratings(db: Session = Depends(get_db), _: User = Depends(current_user)):
    return [{"user_id": row.user_id, "book_id": row.book_id, "rating": row.rating, "review": row.review} for row in db.query(Rating).all()]


@router.post("/favorites/{book_id}")
def favorite(book_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    if not db.query(Favorite).filter(Favorite.user_id == user.id, Favorite.book_id == book_id).first():
        db.add(Favorite(user_id=user.id, book_id=book_id))
        db.commit()
    return {"saved": True}


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db), user: User = Depends(current_user)):
    recs = recommend_books(db, user.id, "", 5)
    history = [serialize_book(row.book) for row in user.borrows[-5:]]
    favorites = db.query(Favorite).filter(Favorite.user_id == user.id).count()
    return {
        "user": user_payload(user),
        "recommended": [{"book": serialize_book(item["book"]), "score": item["score"]} for item in recs],
        "borrowing_history": history,
        "favorite_categories": [item.strip() for item in user.interests.split(",") if item.strip()],
        "stats": {"borrowed": len(user.borrows), "ratings": len(user.ratings), "favorites": favorites},
    }


@router.get("/analytics")
def system_analytics(db: Session = Depends(get_db), _: User = Depends(require_roles("librarian", "admin"))):
    return analytics(db)


@router.get("/rag/documents")
def rag_documents(_: User = Depends(current_user)):
    return project_documents_status()


@router.get("/authors", response_model=list[AuthorOut])
def list_authors(db: Session = Depends(get_db)):
    results = (
        db.query(Author.id, Author.name, func.count(Book.id).label("book_count"))
        .outerjoin(Book, Book.author_id == Author.id)
        .group_by(Author.id, Author.name)
        .order_by(Author.name.asc())
        .all()
    )
    return [{"id": r.id, "name": r.name, "book_count": r.book_count} for r in results]


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db)):
    results = (
        db.query(Category.id, Category.name, Category.department, func.count(Book.id).label("book_count"))
        .outerjoin(Book, Book.category_id == Category.id)
        .group_by(Category.id, Category.name, Category.department)
        .order_by(Category.name.asc())
        .all()
    )
    return [{"id": r.id, "name": r.name, "department": r.department, "book_count": r.book_count} for r in results]


@router.get("/eresources", response_model=list[EResourceOut])
def list_eresources(db: Session = Depends(get_db)):
    return db.query(EResource).order_by(EResource.id.asc()).all()

@router.get("/users")
def list_users(db: Session = Depends(get_db), _: User = Depends(require_roles("admin"))):
    users = db.query(User).all()
    return [user_payload(u) for u in users]

