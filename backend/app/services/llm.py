import re

from sqlalchemy.orm import Session

from app.models import User
from app.services.library_tools import (
    NOT_AVAILABLE,
    check_book_availability,
    get_book_summary,
    get_syllabus,
    normalize_book_query,
    recommend_from_syllabus,
    reserve_book,
    search_ebooks,
    search_library_books,
    search_previous_question_papers,
)


STOP_WORDS = {
    "a", "an", "the", "book", "books", "textbook", "textbooks", "please", "me",
    "give", "find", "show", "need", "want", "recommend", "recommended", "recommendation",
    "library", "have", "has", "do", "you", "is", "are", "there", "available", "availability",
    "ebook", "ebooks", "digital", "copy", "copies", "on", "about", "for", "my", "current",
    "semester", "subject", "topic", "reserve", "summary", "summarize", "of", "in",
    "based", "can", "particularly", "prefer", "refer", "syllabus", "to", "upon",
}


def _intent(message: str) -> str:
    text = message.lower()
    if "reserve" in text:
        return "reserve_book"
    if "question paper" in text or "previous paper" in text or "exam paper" in text:
        return "question_papers"
    if "ebook" in text or "e-book" in text or "digital book" in text:
        return "ebook_search"
    if "summary" in text or "summarize" in text:
        return "book_summary"
    if "available" in text or "availability" in text or "do you have" in text:
        return "availability"
    return "syllabus_recommendation"


def _semester(message: str, user: User | None) -> int:
    match = re.search(r"(?:semester|sem)\s*[-:]?\s*([1-8])", message, re.IGNORECASE)
    return int(match.group(1)) if match else (user.semester if user else 0)


def _search_query(message: str) -> str:
    quoted = re.search(r"""["']([^"']+)["']""", message)
    if quoted:
        return quoted.group(1).strip()
    words = re.findall(r"[A-Za-z0-9+#.]+", message)
    useful = [word for word in words if word.lower() not in STOP_WORDS and not word.isdigit()]
    return normalize_book_query(" ".join(useful).strip())


def _book_payload(book: dict, reason: str) -> dict:
    availability = book["available_copies"] > 0
    description = book.get("description") or ""
    call_number = re.search(r"Call Number:\s*([^.]+(?:\.[^.]+)?)", description, re.IGNORECASE)
    return {
        **book,
        "available": availability,
        "copies": book["available_copies"],
        "location": f"Call Number {call_number.group(1).strip()}" if call_number else "Not recorded in the library database",
        "reason": reason,
    }


def _format_books(books: list[dict]) -> str:
    lines = ["Recommended Books"]
    for index, book in enumerate(books, start=1):
        lines.append(f"{index}. {book['title']} by {book['author']}")
        lines.append(f"Reason: {book['reason']}")
        lines.append(
            f"Availability: {book['available_copies']} "
            f"{'copy' if book['available_copies'] == 1 else 'copies'} available"
            if book["available_copies"] > 0
            else "Availability: Currently unavailable"
        )
        lines.append(f"Location: {book['location']}")
    return "\n".join(lines)


def _empty_response(intent: str, tools_used: list[str], context: list[dict] | None = None) -> dict:
    return {
        "intent": intent,
        "provider": "Library Tool Agent",
        "answer": NOT_AVAILABLE,
        "books": [],
        "ebooks": [],
        "rag_context": context or [],
        "tools_used": tools_used,
    }


def generate_chat_response(db: Session, message: str, user: User | None) -> dict:
    intent = _intent(message)
    query = _search_query(message)
    tools_used: list[str] = []
    context: list[dict] = []

    if intent == "ebook_search":
        tools_used.append("search_ebooks")
        ebooks = search_ebooks(db, query)
        if not ebooks:
            response = _empty_response(intent, tools_used)
            response["answer"] = "No matching ebook is available in the current library database."
            return response
        lines = ["Ebook Access"]
        for index, ebook in enumerate(ebooks, start=1):
            lines.append(f"{index}. {ebook['title']} ({ebook['publisher'] or 'Publisher not recorded'})")
            lines.append(f"Access: {ebook['url']}")
        return {
            "intent": intent,
            "provider": "Library Tool Agent",
            "answer": "\n".join(lines),
            "books": [],
            "ebooks": ebooks,
            "rag_context": [],
            "tools_used": tools_used,
        }

    if intent == "question_papers":
        tools_used.append("search_previous_question_papers")
        papers = search_previous_question_papers(query or message)
        if not papers:
            return {
                **_empty_response(intent, tools_used),
                "answer": "No matching previous question-paper information was found in the current library database.",
            }
        context = [
            {"source": f"Previous question paper: {paper['subject']}", "text": paper["text"], "score": paper["score"]}
            for paper in papers
        ]
        answer = "Previous Question Papers\n" + "\n".join(
            f"{index}. {paper['subject']}: {paper['text']}" for index, paper in enumerate(papers, start=1)
        )
        return {
            "intent": intent,
            "provider": "Library Tool Agent",
            "answer": answer,
            "books": [],
            "ebooks": [],
            "rag_context": context,
            "tools_used": tools_used,
        }

    tools_used.append("search_library_books")
    books = search_library_books(db, subject=query, limit=8)

    if intent == "availability":
        if not books:
            return _empty_response(intent, tools_used)
        tools_used.append("check_book_availability")
        payload = []
        for book in books:
            availability = check_book_availability(db, book["id"])
            payload.append(
                _book_payload(
                    book,
                    "Matched the requested title, author, subject, or topic in the library catalogue.",
                )
            )
        return {
            "intent": intent,
            "provider": "Library Tool Agent",
            "answer": _format_books(payload),
            "books": payload,
            "ebooks": [],
            "rag_context": [],
            "tools_used": tools_used,
        }

    if intent == "book_summary":
        if not books:
            return _empty_response(intent, tools_used)
        tools_used.append("get_book_summary")
        result = get_book_summary(db, books[0]["id"])
        book = _book_payload(books[0], "Matched the requested book in the library catalogue.")
        return {
            "intent": intent,
            "provider": "Library Tool Agent",
            "answer": (
                f"Book Summary\n{book['title']} by {book['author']}\n\n{result['summary']}\n\n"
                f"Availability: {book['available_copies']} copies available\n"
                f"Location: {book['location']}"
            ),
            "books": [book],
            "ebooks": [],
            "rag_context": [],
            "tools_used": tools_used,
        }

    if intent == "reserve_book":
        if not books:
            return _empty_response(intent, tools_used)
        tools_used.extend(["check_book_availability", "reserve_book"])
        availability = check_book_availability(db, books[0]["id"])
        if not availability["available"]:
            return {
                **_empty_response(intent, tools_used),
                "answer": f"{books[0]['title']} is currently unavailable and could not be reserved.",
            }
        result = reserve_book(db, books[0]["id"], user.id)
        refreshed = search_library_books(db, title=books[0]["title"], limit=1)[0]
        payload = _book_payload(refreshed, "Reserved from the matching library catalogue record.")
        return {
            "intent": intent,
            "provider": "Library Tool Agent",
            "answer": (
                f"Reservation\n{result['message']}\n"
                f"Book: {payload['title']} by {payload['author']}\n"
                f"Availability: {payload['available_copies']} unreserved copies remaining\n"
                f"Location: {payload['location']}"
            ),
            "books": [payload],
            "ebooks": [],
            "rag_context": [],
            "tools_used": tools_used,
        }

    department = user.department if user else "CSE"
    semester = _semester(message, user)
    tools_used = ["get_syllabus", "recommend_from_syllabus", "search_library_books"]
    syllabus = get_syllabus(department, semester, query)
    recommendations = recommend_from_syllabus(syllabus["topics"], query)

    catalog_books: list[dict] = []
    seen_ids: set[int] = set()
    explicit_subject = bool(query)
    search_terms = [query] if explicit_subject else [item["topic"] for item in recommendations]
    for term in search_terms:
        if not term:
            continue
        per_topic_limit = 5 if explicit_subject else 2
        for book in search_library_books(db, subject=term, limit=per_topic_limit):
            if book["id"] not in seen_ids:
                book_topic = next(
                    (item["topic"] for item in recommendations if item["topic"].lower() in f"{book['subject']} {book['title']}".lower()),
                    query or term,
                )
                catalog_books.append(
                    _book_payload(book, f"Relevant to the syllabus topic: {book_topic}.")
                )
                seen_ids.add(book["id"])
            if len(catalog_books) >= 5:
                break
        if len(catalog_books) >= 5:
            break

    if not catalog_books:
        return _empty_response(intent, tools_used)

    context = [
        {"source": f"{department} Semester {semester} syllabus", "text": chunk[:500], "score": 1}
        for chunk in syllabus["syllabus_extracts"][:2]
    ]
    return {
        "intent": intent,
        "provider": "Library Tool Agent",
        "answer": _format_books(catalog_books),
        "books": catalog_books,
        "ebooks": [],
        "rag_context": context,
        "tools_used": tools_used,
    }
