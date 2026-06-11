import unittest

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.deps import require_roles
from app.api.routes import login, register
from app.database import Base
from app.models import User
from app.schemas import LoginRequest, UserCreate


class RoleAuthTests(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)
        self.db = sessionmaker(bind=engine)()

    def tearDown(self):
        self.db.close()

    def test_student_requires_department_and_semester(self):
        with self.assertRaises(ValidationError):
            UserCreate(
                name="Student",
                email="student@example.com",
                password="password123",
                role="student",
            )

    def test_staff_registration_does_not_require_academic_fields(self):
        response = register(
            UserCreate(
                name="Librarian",
                email="librarian@example.com",
                password="password123",
                role="librarian",
            ),
            self.db,
        )

        self.assertEqual(response["user"]["role"], "librarian")
        self.assertEqual(response["user"]["department"], "")
        self.assertEqual(response["user"]["semester"], 0)

    def test_login_rejects_incorrect_selected_role(self):
        register(
            UserCreate(
                name="Administrator",
                email="admin@example.com",
                password="password123",
                role="admin",
            ),
            self.db,
        )

        with self.assertRaises(HTTPException) as raised:
            login(
                LoginRequest(
                    email="admin@example.com",
                    password="password123",
                    role="librarian",
                ),
                self.db,
            )

        self.assertEqual(raised.exception.status_code, 403)

    def test_book_management_roles_allow_admin_and_librarian(self):
        guard = require_roles("librarian", "admin")
        librarian = User(
            name="Librarian",
            email="librarian@example.com",
            password_hash="test",
            role="librarian",
        )
        administrator = User(
            name="Administrator",
            email="admin@example.com",
            password_hash="test",
            role="admin",
        )

        self.assertIs(guard(librarian), librarian)
        self.assertIs(guard(administrator), administrator)

    def test_book_management_role_rejects_student(self):
        guard = require_roles("librarian", "admin")
        student = User(
            name="Student",
            email="student@example.com",
            password_hash="test",
            role="student",
        )

        with self.assertRaises(HTTPException) as raised:
            guard(student)

        self.assertEqual(raised.exception.status_code, 403)


if __name__ == "__main__":
    unittest.main()
