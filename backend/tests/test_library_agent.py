import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import Author, Book, Category, EResource, User
from app.services.llm import generate_chat_response


class LibraryAgentTests(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)
        self.db = sessionmaker(bind=engine)()

        author = Author(name="Test Author")
        category = Category(name="Artificial Intelligence", department="CSE")
        database_category = Category(name="Database Management Systems", department="CSE")
        algorithms_category = Category(name="Algorithms", department="CSE")
        user = User(
            name="Student",
            email="student@test.local",
            password_hash="test",
            department="CSE",
            semester=5,
        )
        self.db.add_all([author, category, database_category, algorithms_category, user])
        self.db.flush()
        self.db.add(
            Book(
                title="Artificial Intelligence Foundations",
                author_id=author.id,
                category_id=category.id,
                isbn="TEST-1",
                subject="Artificial Intelligence",
                keywords="search, intelligent agents",
                department="CSE",
                description="Covers search algorithms and intelligent agents.",
                total_copies=3,
                available_copies=2,
                issued_copies=1,
                reserved_copies=0,
            )
        )
        self.db.add_all(
            [
                Book(
                    title="Database System Concepts",
                    author_id=author.id,
                    category_id=database_category.id,
                    isbn="TEST-DBMS",
                    subject="Database Management Systems",
                    keywords="database, SQL, normalization, transactions",
                    department="CSE",
                    description="Call Number: 005.74 SIL. Covers SQL and normalization.",
                    total_copies=6,
                    available_copies=6,
                    issued_copies=0,
                    reserved_copies=0,
                ),
                Book(
                    title="Design and Analysis of Algorithms",
                    author_id=author.id,
                    category_id=algorithms_category.id,
                    isbn="TEST-ALGO",
                    subject="Algorithms",
                    keywords="algorithms, complexity",
                    department="CSE",
                    description="Covers algorithm design.",
                    total_copies=200,
                    available_copies=200,
                    issued_copies=0,
                    reserved_copies=0,
                ),
            ]
        )
        self.db.add(
            EResource(
                title="Artificial Intelligence Digital Library",
                publisher="Test Publisher",
                url="https://example.test/ai",
                subscription_period="2026",
            )
        )
        self.db.commit()
        self.user = user

    def tearDown(self):
        self.db.close()

    def test_availability_uses_catalogue_values(self):
        response = generate_chat_response(self.db, "Do you have a book on artificial intelligence?", self.user)
        self.assertEqual(response["intent"], "availability")
        self.assertEqual(response["books"][0]["available_copies"], 2)
        self.assertIn("check_book_availability", response["tools_used"])

    def test_recommendation_follows_syllabus_workflow(self):
        response = generate_chat_response(self.db, "Recommend an AI book for semester 5", self.user)
        self.assertEqual(
            response["tools_used"],
            ["get_syllabus", "recommend_from_syllabus", "search_library_books"],
        )
        self.assertEqual(response["books"][0]["title"], "Artificial Intelligence Foundations")

    def test_ebook_search_returns_only_eresources(self):
        response = generate_chat_response(self.db, "Give me an ebook on artificial intelligence", self.user)
        self.assertEqual(response["intent"], "ebook_search")
        self.assertEqual(response["ebooks"][0]["url"], "https://example.test/ai")
        self.assertEqual(response["books"], [])

    def test_reservation_persists_and_updates_counts(self):
        response = generate_chat_response(self.db, "Reserve artificial intelligence", self.user)
        self.assertEqual(response["intent"], "reserve_book")
        self.assertIn("reserved successfully", response["answer"].lower())
        self.assertEqual(response["books"][0]["available_copies"], 1)
        self.assertEqual(response["books"][0]["reserved_copies"], 1)

    def test_unknown_book_uses_required_message(self):
        response = generate_chat_response(self.db, "Do you have a book on underwater basket weaving?", self.user)
        self.assertEqual(
            response["answer"],
            "The requested book is not available in the current library database.",
        )

    def test_dbms_request_never_falls_back_to_algorithms(self):
        response = generate_chat_response(self.db, "Recommend book to prefer for DBMS", self.user)

        self.assertTrue(response["books"])
        self.assertTrue(
            all(book["subject"] == "Database Management Systems" for book in response["books"])
        )
        self.assertEqual(response["books"][0]["title"], "Database System Concepts")
        self.assertEqual(response["books"][0]["location"], "Call Number 005.74 SIL")
        self.assertNotIn("score", response["books"][0])

    def test_database_word_maps_to_dbms(self):
        response = generate_chat_response(self.db, "Particularly for database", self.user)

        self.assertTrue(response["books"])
        self.assertEqual(response["books"][0]["subject"], "Database Management Systems")

    def test_generic_syllabus_request_uses_semester_topics(self):
        self.user.semester = 4
        response = generate_chat_response(
            self.db,
            "Can you recommend the books to refer based upon my syllabus?",
            self.user,
        )

        self.assertTrue(response["books"])
        self.assertIn("Design and Analysis of Algorithms", [book["title"] for book in response["books"]])


if __name__ == "__main__":
    unittest.main()
