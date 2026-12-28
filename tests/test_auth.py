import json
import os
import tempfile
import unittest
from unittest.mock import patch

from fastapi import HTTPException
from starlette.requests import Request

from src import auth
from src.auth import hash_password, load_teacher_hashes, require_teacher, verify_password


class TeacherPasswordTests(unittest.TestCase):
    def test_password_hash_verifies_only_the_original_password(self):
        password_hash = hash_password("teacher-secret")

        self.assertTrue(verify_password("teacher-secret", password_hash))
        self.assertFalse(verify_password("different-secret", password_hash))

    def test_password_hash_uses_a_unique_salt(self):
        first_hash = hash_password("teacher-secret")
        second_hash = hash_password("teacher-secret")

        self.assertNotEqual(first_hash, second_hash)

    def test_invalid_teacher_configuration_is_reported(self):
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8") as file:
            json.dump({"teachers": [{"username": "teacher", "password_hash": "invalid"}]}, file)
            file.flush()
            with patch.dict(os.environ, {"TEACHERS_FILE": file.name}):
                with self.assertRaises(HTTPException) as error:
                    load_teacher_hashes()

        self.assertEqual(error.exception.status_code, 503)

    def test_only_a_configured_teacher_session_is_authorized(self):
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8") as file:
            json.dump(
                {
                    "teachers": [
                        {
                            "username": "teacher",
                            "password_hash": hash_password("teacher-secret"),
                        }
                    ]
                },
                file,
            )
            file.flush()
            with (
                patch.dict(os.environ, {"TEACHERS_FILE": file.name}),
                patch.object(auth, "SESSION_SECRET_CONFIGURED", True),
            ):
                anonymous_request = Request(
                    {"type": "http", "headers": [], "session": {}}
                )
                with self.assertRaises(HTTPException) as error:
                    require_teacher(anonymous_request)
                self.assertEqual(error.exception.status_code, 401)

                teacher_request = Request(
                    {
                        "type": "http",
                        "headers": [],
                        "session": {"teacher": "teacher"},
                    }
                )
                self.assertEqual(require_teacher(teacher_request), "teacher")

    def test_removed_teacher_session_is_revoked(self):
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8") as file:
            json.dump({"teachers": []}, file)
            file.flush()
            with (
                patch.dict(os.environ, {"TEACHERS_FILE": file.name}),
                patch.object(auth, "SESSION_SECRET_CONFIGURED", True),
            ):
                request = Request(
                    {
                        "type": "http",
                        "headers": [],
                        "session": {"teacher": "removed-teacher"},
                    }
                )
                with self.assertRaises(HTTPException) as error:
                    require_teacher(request)

        self.assertEqual(error.exception.status_code, 401)
        self.assertEqual(request.session, {})


if __name__ == "__main__":
    unittest.main()
