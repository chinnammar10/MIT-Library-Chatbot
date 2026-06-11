from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.services.rag import retrieve_context
from app.services.recommender import recommend_books, search_books, serialize_book


def _intent(message: str) -> str:
    text = message.lower()
    if "similar" in text:
        return "similar_books"
    if "available" in text or "library" in text:
        return "availability"
    if "beginner" in text:
        return "beginner_recommendation"
    if "exam" in text or "semester" in text or "normalization" in text or "joins" in text:
        return "exam_help"
    return "recommendation"


def generate_chat_response(db: Session, message: str, user_id: int | None) -> dict:
    intent = _intent(message)
    books = recommend_books(db, user_id, message, 5) if user_id else [
        {"book": book, "score": 0.5, "reason": "Matched your search query."} for book in search_books(db, message, 5)
    ]
    context = retrieve_context(db, message)
    book_payload = [serialize_book(item["book"]) | {"score": item["score"], "reason": item["reason"]} for item in books]

    if not book_payload:
        reply = "I could not find a strong match yet. Try a subject, author, ISBN, or topic such as DBMS normalization, AI, Machine Learning, or Cyber Security."
    else:
        lines = [f"I found {len(book_payload)} useful books for you:"]
        for index, book in enumerate(book_payload, start=1):
            status = f"Available: {book['available_copies']}, Issued: {book['issued_copies']}, Reserved: {book['reserved_copies']}"
            lines.append(f"{index}. {book['title']} by {book['author']} - {status}")
        if intent == "exam_help" and context:
            lines.append("For exam prep, focus on: " + "; ".join(item["text"] for item in context[:2]))
        lines.append("Would you like theory-based, practical, or exam-focused books?")
        reply = "\n".join(lines)

    return {
        "intent": intent,
        "provider": get_settings().llm_provider,
        "answer": reply,
        "books": book_payload,
        "rag_context": context,
    }
