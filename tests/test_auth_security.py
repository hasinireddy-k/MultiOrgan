import unittest
from unittest.mock import patch

from werkzeug.security import check_password_hash

import app as app_module


class AuthenticationSecurityTests(unittest.TestCase):
    def test_registration_stores_a_password_hash(self):
        with app_module.app.test_client() as client:
            with patch.object(app_module, "_load_doctor_registry", return_value=[]):
                with patch.object(app_module, "_save_doctor_registry") as save_registry:
                    response = client.post(
                        "/doctor/login",
                        data={
                            "auth_mode": "register",
                            "username": "new-doctor",
                            "password": "pässword",
                            "doctor_name": "Dr. Example",
                            "staff_id": "123",
                            "hospital_name": "Example Hospital",
                            "doctor_email": "doctor@example.test",
                        },
                    )

        self.assertEqual(response.status_code, 302)
        saved_doctors = save_registry.call_args.args[0]
        saved_password = saved_doctors[0]["password"]
        self.assertTrue(app_module._is_password_hash(saved_password))
        self.assertTrue(check_password_hash(saved_password, "pässword"))

    def test_plaintext_legacy_password_is_upgraded_after_login(self):
        doctors = [{
            "username": "legacy-doctor",
            "password": "pässword",
            "name": "Dr. Legacy",
            "staff_id": "123",
            "hospital_name": "Example Hospital",
            "doctor_email": "doctor@example.test",
        }]
        with app_module.app.test_client() as client:
            with patch.object(app_module, "_load_doctor_registry", return_value=doctors):
                with patch.object(app_module, "_save_doctor_registry") as save_registry:
                    response = client.post(
                        "/doctor/login",
                        data={
                            "auth_mode": "login",
                            "username": "legacy-doctor",
                            "password": "pässword",
                        },
                    )

        self.assertEqual(response.status_code, 302)
        saved_password = save_registry.call_args.args[0][0]["password"]
        self.assertTrue(app_module._is_password_hash(saved_password))
        self.assertTrue(check_password_hash(saved_password, "pässword"))

    def test_default_demo_credentials_are_disabled_without_production_secrets(self):
        with app_module.app.test_client() as client:
            with patch.object(app_module, "DOCTOR_USERNAME", ""):
                with patch.object(app_module, "DOCTOR_PASSWORD", ""):
                    with patch.object(app_module, "_load_doctor_registry", return_value=[]):
                        response = client.post(
                            "/doctor/login",
                            data={
                                "auth_mode": "login",
                                "username": "doctor",
                                "password": "doctor123",
                            },
                        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Invalid credentials", response.data)

    def test_demo_credentials_are_not_shown_in_production(self):
        with app_module.app.test_client() as client:
            with patch.object(app_module, "APP_ENV", "production"):
                response = client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b"doctor123", response.data)


if __name__ == "__main__":
    unittest.main()
