import json
import re
from pathlib import Path

from sqlalchemy import case, or_
from sqlalchemy.orm import Session

from app.models import Author, Book, Category, EResource, Reservation
from app.services.recommender import serialize_book


NOT_AVAILABLE = "The requested book is not available in the current library database."
SYLLABUS_CACHE_PATH = Path(__file__).resolve().parents[2] / "syllabus_cache.json"

SEARCH_ALIASES = {
    "ai": "artificial intelligence",
    "artificial intelligence": "artificial intelligence",
    "dbms": "database management systems",
    "database": "database management systems",
    "database management": "database management systems",
    "ml": "machine learning",
    "machine learning": "machine learning",
    "cn": "computer networks",
    "computer network": "computer networks",
    "os": "operating systems",
    "operating system": "operating systems",
    "dsa": "data structures algorithms",
    "data structure": "data structures",
    "cyber security": "cyber security",
    "cybersecurity": "cyber security",
}

SEARCH_NOISE = {
    "based", "book", "books", "college", "current", "particularly", "prefer",
    "recommend", "reference", "refer", "related", "semester", "study", "syllabus",
    "topic", "upon",
}

FALLBACK_SYLLABUS = {
    1: ["Mathematics", "Physics", "Electrical Engineering", "Civil Engineering", "C Programming"],
    2: ["Mathematics", "Chemistry", "Electronics", "Mechanical Engineering", "English"],
    3: ["Mathematics", "Digital Design", "Computer Organization", "Operating Systems", "Data Structures", "Java", "C++"],
    4: ["Algorithms", "Microcontroller", "Software Engineering", "Python", "Biology"],
    5: ["Computer Networks", "Database Management Systems", "Automata Theory", "Artificial Intelligence", "Machine Learning"],
    6: ["System Software", "Computer Graphics", "Web Technology", "Cryptography", "Deep Learning"],
    7: ["Cloud Computing", "Big Data Analytics", "IoT", "Internet of Things"],
    8: ["Internship", "Project Work"],
}

QUESTION_PAPER_TOPICS = [
    {
        "subject": "Database Management Systems",
        "text": "Normalization, SQL joins, functional dependencies, transactions, and schedules.",
    },
    {
        "subject": "Artificial Intelligence",
        "text": "Search algorithms, knowledge representation, intelligent agents, and machine learning basics.",
    },
]


def _load_syllabus_cache() -> dict:
    if not SYLLABUS_CACHE_PATH.exists():
        return {}
    try:
        return json.loads(SYLLABUS_CACHE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


SYLLABUS_CACHE = _load_syllabus_cache()


def normalize_book_query(value: str) -> str:
    text = re.sub(r"[^a-z0-9+# ]+", " ", value.lower())
    text = re.sub(r"\s+", " ", text).strip()
    for alias in sorted(SEARCH_ALIASES, key=len, reverse=True):
        if re.search(rf"\b{re.escape(alias)}\b", text):
            return SEARCH_ALIASES[alias]
    terms = [term for term in text.split() if len(term) > 1 and term not in SEARCH_NOISE]
    return " ".join(terms)


def _search_terms(value: str) -> list[str]:
    normalized = normalize_book_query(value)
    terms = [term for term in normalized.split() if len(term) > 1]
    return list(dict.fromkeys([normalized, *terms])) if normalized else []


def _book_relevance(book: Book, normalized: str, terms: list[str]) -> float:
    title = (book.title or "").lower()
    subject = (book.subject or "").lower()
    category = (book.category_relation.name if book.category_relation else "").lower()
    author = (book.author_relation.name if book.author_relation else "").lower()
    keywords = (book.keywords or "").lower()
    description = (book.description or "").lower()

    score = 0.0
    if normalized:
        if normalized == subject or normalized == category:
            score += 120
        elif normalized in subject or normalized in category:
            score += 90
        if normalized in title:
            score += 80
        if normalized in keywords:
            score += 45
        if normalized in author:
            score += 40
        if normalized in description:
            score += 20

    for term in terms:
        score += 18 if term in subject else 0
        score += 14 if term in category else 0
        score += 12 if term in title else 0
        score += 6 if term in keywords else 0
        score += 5 if term in author else 0
        score += 2 if term in description else 0
    return score


def search_library_books(
    db: Session,
    title: str = "",
    subject: str = "",
    semester: str = "",
    author: str = "",
    limit: int = 10,
) -> list[dict]:
    query = db.query(Book).outerjoin(Author, Book.author_id == Author.id).outerjoin(
        Category, Book.category_id == Category.id
    )
    filters = []
    relevance_query = " ".join(part for part in [title, subject, author] if part).strip()
    normalized = normalize_book_query(relevance_query)
    terms = _search_terms(relevance_query)
    if title:
        title_terms = _search_terms(title)
        if not title_terms:
            return []
        filters.append(or_(*[Book.title.ilike(f"%{term}%") for term in title_terms]))
    if subject:
        subject_terms = _search_terms(subject)
        searchable_terms = [term for term in subject_terms if len(term) > 2]
        if not searchable_terms:
            return []
        filters.append(
            or_(*[
                field.ilike(f"%{term}%")
                for term in searchable_terms
                for field in (Book.subject, Book.title, Book.keywords, Book.description, Category.name)
            ])
        )
    if author:
        author_terms = _search_terms(author)
        if not author_terms:
            return []
        filters.append(or_(*[Author.name.ilike(f"%{term}%") for term in author_terms]))
    if semester:
        filters.append(
            or_(
                Book.keywords.ilike(f"%semester {semester}%"),
                Book.description.ilike(f"%semester {semester}%"),
            )
        )
    if not filters:
        return []

    candidates = (
        query.filter(*filters)
        .order_by(
            case((Book.available_copies > 0, 1), else_=0).desc(),
            Book.popularity_score.desc(),
        )
        .limit(max(limit * 20, 100))
        .all()
    )
    ranked = sorted(
        candidates,
        key=lambda book: (
            _book_relevance(book, normalized, terms),
            book.available_copies > 0,
            book.popularity_score,
        ),
        reverse=True,
    )
    relevant = [book for book in ranked if _book_relevance(book, normalized, terms) > 0]
    return [serialize_book(book) for book in relevant[:limit]]


def search_ebooks(db: Session, query: str, limit: int = 10) -> list[dict]:
    if not query.strip():
        return []
    terms = [term for term in re.findall(r"[a-z0-9+#]+", query.lower()) if len(term) > 2]
    filters = []
    for term in terms:
        like = f"%{term}%"
        filters.extend([EResource.title.ilike(like), EResource.publisher.ilike(like)])
    if not filters:
        filters = [EResource.title.ilike(f"%{query.strip()}%")]
    rows = db.query(EResource).filter(or_(*filters)).limit(limit).all()
    return [
        {
            "id": row.id,
            "title": row.title,
            "publisher": row.publisher,
            "url": row.url,
            "subscription_period": row.subscription_period,
            "is_perpetual": bool(row.is_perpetual),
        }
        for row in rows
    ]


def get_syllabus(department: str, semester: int, subject: str = "") -> dict:
    department_key = (department or "cse").lower()
    chunks = SYLLABUS_CACHE.get(department_key, {}).get(str(semester), [])
    if subject and chunks:
        subject_terms = [term for term in re.findall(r"[a-z0-9]+", subject.lower()) if len(term) > 2]
        ranked = sorted(
            chunks,
            key=lambda chunk: sum(term in chunk.lower() for term in subject_terms),
            reverse=True,
        )
        matching = [chunk for chunk in ranked if any(term in chunk.lower() for term in subject_terms)]
        chunks = matching[:3]
    else:
        chunks = chunks[:3]
    return {
        "department": department,
        "semester": semester,
        "subject": subject,
        "topics": FALLBACK_SYLLABUS.get(semester, []),
        "syllabus_extracts": chunks,
    }


def recommend_from_syllabus(topics: list[str], subject: str = "", limit: int = 8) -> list[dict]:
    requested = subject.strip().lower()
    ranked = []
    for topic in topics:
        score = 1.0 if requested and (requested in topic.lower() or topic.lower() in requested) else 0.5
        ranked.append(
            {
                "query": subject or topic,
                "topic": topic,
                "score": score,
                "reason": f"Relevant to the syllabus topic: {topic}.",
            }
        )
    return sorted(ranked, key=lambda item: item["score"], reverse=True)[:limit]


def check_book_availability(db: Session, book_id: int) -> dict:
    book = db.get(Book, book_id)
    if not book:
        return {"book_id": book_id, "found": False, "available": False, "copies": 0}
    return {
        "book_id": book.id,
        "found": True,
        "available": book.available_copies > 0,
        "copies": book.available_copies,
        "reserved_copies": book.reserved_copies,
    }


def reserve_book(db: Session, book_id: int, user_id: int) -> dict:
    book = db.get(Book, book_id)
    if not book:
        return {"reserved": False, "message": NOT_AVAILABLE}
    existing = (
        db.query(Reservation)
        .filter(
            Reservation.book_id == book_id,
            Reservation.user_id == user_id,
            Reservation.status == "active",
        )
        .first()
    )
    if existing:
        return {"reserved": True, "reservation_id": existing.id, "message": "This book is already reserved for you."}
    if book.available_copies <= 0:
        return {"reserved": False, "message": "No copy is currently available to reserve."}

    reservation = Reservation(book_id=book_id, user_id=user_id)
    book.available_copies -= 1
    book.reserved_copies += 1
    db.add(reservation)
    db.commit()
    db.refresh(reservation)
    return {"reserved": True, "reservation_id": reservation.id, "message": "Book reserved successfully."}


def get_book_summary(db: Session, book_id: int) -> dict:
    book = db.get(Book, book_id)
    if not book:
        return {"found": False, "summary": NOT_AVAILABLE}
    summary = book.description.strip() or (
        f"{book.title} is catalogued under {book.subject}. "
        f"Keywords: {book.keywords or 'not recorded'}."
    )
    return {"found": True, "book": serialize_book(book), "summary": summary}


def search_previous_question_papers(query: str, limit: int = 5) -> list[dict]:
    terms = [term for term in re.findall(r"[a-z0-9]+", query.lower()) if len(term) > 2]
    matches = []
    for paper in QUESTION_PAPER_TOPICS:
        haystack = f"{paper['subject']} {paper['text']}".lower()
        score = sum(term in haystack for term in terms)
        if score:
            matches.append({**paper, "score": score})
    return sorted(matches, key=lambda item: item["score"], reverse=True)[:limit]
