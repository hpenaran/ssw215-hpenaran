import os
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import app as app_module
from openai import OpenAIError
from backend.schemas.ai_schemas import ProjectUpdateDTO
from backend.services.ai_service import (
    AIConfigurationError,
    AIProcessingError,
    polish_project_update,
)


class ProjectUpdateSchemaTests(unittest.TestCase):
    def test_trims_fields_and_accepts_valid_update(self):
        result = ProjectUpdateDTO.model_validate(
            {
                "title": "  Dashboard update ",
                "polished_update": "  I completed the dashboard layout. ",
                "key_points": ["  Completed the dashboard layout.  "],
            }
        )

        self.assertEqual(result.title, "Dashboard update")
        self.assertEqual(result.polished_update, "I completed the dashboard layout.")
        self.assertEqual(result.key_points, ["Completed the dashboard layout."])

    def test_rejects_empty_fields_wrong_types_and_extra_fields(self):
        valid = {
            "title": "Update",
            "polished_update": "I updated the page.",
            "key_points": ["Updated the page."],
        }
        invalid_results = [
            {**valid, "title": "   "},
            {**valid, "key_points": []},
            {**valid, "key_points": [" "]},
            {**valid, "title": 12},
            {**valid, "unexpected": "field"},
        ]

        for value in invalid_results:
            with self.subTest(value=value), self.assertRaises(ValueError):
                ProjectUpdateDTO.model_validate(value)

    def test_missing_api_key_fails_without_request(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}), patch(
            "backend.services.ai_service.OpenAI"
        ) as openai_client:
            with self.assertRaises(AIConfigurationError):
                polish_project_update("I updated the dashboard.")

        openai_client.assert_not_called()

    def test_service_makes_one_structured_request(self):
        dto = ProjectUpdateDTO(
            title="Dashboard update",
            polished_update="I updated the dashboard.",
            key_points=["Updated the dashboard."],
        )
        response = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(parsed=dto, refusal=None),
                    finish_reason="stop",
                )
            ]
        )
        client = MagicMock()
        client.beta.chat.completions.parse.return_value = response

        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}), patch(
            "backend.services.ai_service.OpenAI", return_value=client
        ):
            result = polish_project_update("I updated the dashboard.")

        self.assertEqual(result, dto)
        client.beta.chat.completions.parse.assert_called_once()

    def test_service_rejects_invalid_structured_output(self):
        response = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        parsed={
                            "title": "Update",
                            "polished_update": "I updated the page.",
                            "key_points": ["Updated the page."],
                            "extra": "not allowed",
                        },
                        refusal=None,
                    ),
                    finish_reason="stop",
                )
            ]
        )
        client = MagicMock()
        client.beta.chat.completions.parse.return_value = response

        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}), patch(
            "backend.services.ai_service.OpenAI", return_value=client
        ):
            with self.assertRaises(AIProcessingError):
                polish_project_update("I updated the page.")

    def test_service_maps_provider_errors_to_safe_processing_error(self):
        client = MagicMock()
        client.beta.chat.completions.parse.side_effect = OpenAIError(
            "provider details must not reach the user"
        )

        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}), patch(
            "backend.services.ai_service.OpenAI", return_value=client
        ):
            with self.assertRaisesRegex(
                AIProcessingError, "could not process this update"
            ):
                polish_project_update("I updated the dashboard.")


class PolishEndpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app_module.app.config["TESTING"] = True
        projects = app_module.all_projects()
        if not projects:
            raise RuntimeError("The initialized application should have at least one project.")
        cls.project_id = projects[0]["id"]

    def setUp(self):
        self.client = app_module.app.test_client()

    def update_count(self):
        with app_module.connect_db() as connection:
            return connection.execute("SELECT COUNT(*) FROM updates").fetchone()[0]

    def test_rejects_malformed_empty_and_overlong_input(self):
        malformed = self.client.post(
            f"/api/projects/{self.project_id}/updates/polish",
            data="{",
            content_type="application/json",
        )
        empty = self.client.post(
            f"/api/projects/{self.project_id}/updates/polish",
            json={"rough_update": "  "},
        )
        overlong = self.client.post(
            f"/api/projects/{self.project_id}/updates/polish",
            json={"rough_update": "x" * 5001},
        )

        self.assertEqual(malformed.status_code, 400)
        self.assertEqual(empty.status_code, 400)
        self.assertEqual(overlong.status_code, 400)

    def test_missing_project_is_not_found(self):
        response = self.client.post(
            "/api/projects/987654321/updates/polish",
            json={"rough_update": "I updated the dashboard."},
        )

        self.assertEqual(response.status_code, 404)

    def test_success_returns_structured_result_without_persisting(self):
        dto = ProjectUpdateDTO(
            title="Dashboard update",
            polished_update="I updated the dashboard.",
            key_points=["Updated the dashboard."],
        )
        before = self.update_count()
        with patch("app.polish_project_update", return_value=dto) as polish:
            response = self.client.post(
                f"/api/projects/{self.project_id}/updates/polish",
                json={"rough_update": "  I updated the dashboard.  "},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), dto.model_dump())
        polish.assert_called_once_with("I updated the dashboard.")
        self.assertEqual(self.update_count(), before)

    def test_configuration_and_provider_errors_are_safe(self):
        with patch(
            "app.polish_project_update",
            side_effect=AIConfigurationError("AI polishing is not configured."),
        ):
            unavailable = self.client.post(
                f"/api/projects/{self.project_id}/updates/polish",
                json={"rough_update": "I updated the dashboard."},
            )
        with patch(
            "app.polish_project_update",
            side_effect=AIProcessingError("The AI provider could not process this update."),
        ):
            failed = self.client.post(
                f"/api/projects/{self.project_id}/updates/polish",
                json={"rough_update": "I updated the dashboard."},
            )

        self.assertEqual(unavailable.status_code, 503)
        self.assertEqual(failed.status_code, 502)
        self.assertEqual(unavailable.get_json(), {"error": "AI polishing is not configured."})
        self.assertEqual(
            failed.get_json(),
            {"error": "The AI provider could not process this update."},
        )

    def test_missing_api_key_returns_service_unavailable(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}):
            response = self.client.post(
                f"/api/projects/{self.project_id}/updates/polish",
                json={"rough_update": "I updated the dashboard."},
            )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.get_json(),
            {"error": "AI polishing is not configured."},
        )

    def test_persistence_requires_confirmed_polished_text(self):
        before = self.update_count()
        response = self.client.post(
            f"/api/projects/{self.project_id}/updates",
            json={"rough_update": "I updated the dashboard."},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.update_count(), before)


if __name__ == "__main__":
    unittest.main()
