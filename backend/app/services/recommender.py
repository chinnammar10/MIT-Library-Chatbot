from collections import Counter, defaultdict
from math import sqrt
from sqlalchemy import or_, func
from sqlalchemy.orm import Session

from app.models import Book, BorrowHistory, Rating, Recommendation, User, Author, Category

def _tokens(value: str) -> set[str]:
    return {part.strip().lower() for part in value.replace(",", " ").replace(";", " ").split() if len(part.strip()) > 1}

def book_to_text(book: Book) -> str:
    author_name = book.author_relation.name if book.author_relation else ""
    genre_name = book.category_relation.name if book.category_relation else ""
    return " ".join([book.title, author_name, genre_name, book.subject, book.department, book.keywords, book.description])

def serialize_book(book: Book) -> dict:
    return {
        "id": book.id,
        "title": book.title,
        "author": book.author_relation.name if book.author_relation else "Unknown Author",
        "isbn": book.isbn,
        "publisher": book.publisher,
        "genre": book.category_relation.name if book.category_relation else "General",
        "subject": book.subject,
        "keywords": [k.strip() for k in book.keywords.split(",") if k.strip()],
        "department": book.department,
        "description": book.description,
        "total_copies": book.total_copies,
        "available_copies": book.available_copies,
        "issued_copies": book.issued_copies,
        "reserved_copies": book.reserved_copies,
        "popularity_score": book.popularity_score,
    }

def search_books(db: Session, query: str, limit: int = 20) -> list[Book]:
    like = f"%{query}%"
    return (
        db.query(Book)
        .outerjoin(Author, Book.author_id == Author.id)
        .outerjoin(Category, Book.category_id == Category.id)
        .filter(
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
        .order_by(Book.available_copies.desc(), Book.popularity_score.desc())
        .limit(limit)
        .all()
    )

def _content_similarity(user: User, book: Book, query: str = "") -> float:
    user_profile = " ".join([user.department, str(user.semester), user.interests, query])
    profile_tokens = _tokens(user_profile)
    book_tokens = _tokens(book_to_text(book))
    if not profile_tokens or not book_tokens:
        return 0.0
    return len(profile_tokens & book_tokens) / max(len(profile_tokens | book_tokens), 1)

def _collaborative_scores(db: Session, user: User) -> dict[int, float]:
    user_books = {row.book_id for row in db.query(BorrowHistory).filter(BorrowHistory.user_id == user.id).all()}
    user_ratings = {row.book_id: row.rating for row in db.query(Rating).filter(Rating.user_id == user.id).all()}
    if not user_books and not user_ratings:
        return {}

    other_histories = db.query(BorrowHistory).filter(BorrowHistory.user_id != user.id).all()
    by_user: dict[int, set[int]] = defaultdict(set)
    for row in other_histories:
        by_user[row.user_id].add(row.book_id)

    similarity_by_user: dict[int, float] = {}
    for other_user_id, books in by_user.items():
        intersection = len(user_books & books)
        denom = sqrt(max(len(user_books), 1) * max(len(books), 1))
        if intersection:
            similarity_by_user[other_user_id] = intersection / denom

    scores: dict[int, float] = defaultdict(float)
    for other_user_id, similarity in similarity_by_user.items():
        for book_id in by_user[other_user_id]:
            if book_id not in user_books and book_id not in user_ratings:
                scores[book_id] += similarity
    if scores:
        max_score = max(scores.values()) or 1
        scores = {book_id: score / max_score for book_id, score in scores.items()}
    return scores

def recommend_books(db: Session, user_id: int, query: str = "", limit: int = 10) -> list[dict]:
    user = db.get(User, user_id)
    if not user:
        return []

    # Get matching categories/genres for user interests
    interests = [i.strip().lower() for i in user.interests.split(",") if i.strip()]
    
    # Filter candidates to user department, interest categories, plus top 150 popular books
    interest_filters = []
    if interests:
        interest_filters.append(Category.name.in_(interests))
    if user.department:
        interest_filters.append(Book.department.ilike(user.department))
        interest_filters.append(Category.department.ilike(user.department))
        
    candidates_query = (
        db.query(Book)
        .outerjoin(Category, Book.category_id == Category.id)
        .filter(Book.available_copies > 0)
    )
    
    if interest_filters:
        relevant_books = candidates_query.filter(or_(*interest_filters)).limit(150).all()
    else:
        relevant_books = []
        
    popular_books = candidates_query.order_by(Book.popularity_score.desc()).limit(150).all()
    
    # Combined candidates
    candidates_map = {b.id: b for b in (relevant_books + popular_books)}
    candidate_books = list(candidates_map.values())
    
    if not candidate_books:
        return []

    collaborative = _collaborative_scores(db, user)
    max_popularity = max([book.popularity_score for book in candidate_books] or [1]) or 1
    results = []

    for book in candidate_books:
        content_score = _content_similarity(user, book, query)
        preference_score = collaborative.get(book.id, content_score)
        popularity = book.popularity_score / max_popularity
        score = (0.4 * content_score) + (0.4 * preference_score) + (0.2 * popularity)
        if query and any(token in book_to_text(book).lower() for token in _tokens(query)):
            score += 0.25
        reason = "Matched your interests, borrowing patterns, and current library popularity."
        results.append({"book": book, "score": round(score, 4), "reason": reason})

    ranked = sorted(results, key=lambda item: item["score"], reverse=True)[:limit]
    for item in ranked:
        db.add(Recommendation(user_id=user.id, book_id=item["book"].id, score=item["score"], reason=item["reason"]))
    db.commit()
    return ranked

def analytics(db: Session) -> dict:
    # Direct database-side group/counts for optimal performance
    borrowed_query = (
        db.query(Book.title, func.count(BorrowHistory.id))
        .join(BorrowHistory, BorrowHistory.book_id == Book.id)
        .group_by(Book.title)
        .order_by(func.count(BorrowHistory.id).desc())
        .limit(5)
        .all()
    )
    most_borrowed = [{"title": title, "count": count} for title, count in borrowed_query]

    author_query = (
        db.query(Author.name, func.count(Book.id))
        .join(Book, Book.author_id == Author.id)
        .group_by(Author.name)
        .order_by(func.count(Book.id).desc())
        .limit(5)
        .all()
    )
    popular_authors = [{"author": name, "count": count} for name, count in author_query]

    dept_query = (
        db.query(User.department, func.count(BorrowHistory.id))
        .join(BorrowHistory, BorrowHistory.user_id == User.id)
        .group_by(User.department)
        .all()
    )
    department_usage = [{"department": dept, "count": count} for dept, count in dept_query]

    return {
        "most_borrowed": most_borrowed,
        "popular_authors": popular_authors,
        "active_students": db.query(BorrowHistory.user_id).distinct().count(),
        "department_usage": department_usage,
        "totals": {
            "books": db.query(Book).count(),
            "students": db.query(User).filter(User.role == "student").count(),
            "ratings": db.query(Rating).count(),
        },
    }
