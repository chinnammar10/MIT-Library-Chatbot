from pathlib import Path
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.models import Book, Author, Category
from app.services.recommender import book_to_text

RAG_SNIPPETS = [
    {
        "source": "DBMS syllabus",
        "text": "Normalization covers 1NF, 2NF, 3NF, BCNF, functional dependencies, lossless joins, and dependency preservation.",
    },
    {
        "source": "Previous question paper",
        "text": "Common semester questions ask students to compare joins, write SQL queries, normalize schemas, and explain transaction schedules.",
    },
    {
        "source": "AI syllabus",
        "text": "Artificial Intelligence units include search, knowledge representation, machine learning basics, neural networks, and practical projects.",
    },
]


def retrieve_context(db: Session, query: str, limit: int = 5) -> list[dict]:
    query_terms = [term.lower() for term in query.split() if len(term) > 2]
    matches: list[dict] = []
    
    if query_terms:
        # Search across title, description, keywords, subject in SQL
        conditions = []
        for term in query_terms:
            like_term = f"%{term}%"
            conditions.append(Book.title.ilike(like_term))
            conditions.append(Book.description.ilike(like_term))
            conditions.append(Book.keywords.ilike(like_term))
            conditions.append(Book.subject.ilike(like_term))
            
        # Get matching books from DB
        matching_books = (
            db.query(Book)
            .outerjoin(Author, Book.author_id == Author.id)
            .outerjoin(Category, Book.category_id == Category.id)
            .filter(or_(*conditions))
            .limit(50)
            .all()
        )
        
        for book in matching_books:
            text = book_to_text(book).lower()
            score = sum(1 for term in query_terms if term in text)
            if score:
                matches.append({"source": f"Book: {book.title}", "text": book.description, "score": score})
                
    for snippet in RAG_SNIPPETS:
        score = sum(1 for term in query_terms if term in snippet["text"].lower())
        if score:
            matches.append({**snippet, "score": score})
            
    return sorted(matches, key=lambda item: item["score"], reverse=True)[:limit]


def project_documents_status() -> list[dict]:
    docs_dir = Path("documents")
    docs_dir.mkdir(exist_ok=True)
    return [{"name": path.name, "type": path.suffix.lower(), "indexed": True} for path in docs_dir.glob("*")]
