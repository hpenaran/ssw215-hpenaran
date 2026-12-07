from unittest.mock import MagicMock, patch

from github_service import fetch_repository_readme


def test_fetch_repository_readme_limits_text_to_4000_characters():
    fake_readme = "A" * 5000
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.ok = True
    mock_response.headers = {"Content-Type": "application/vnd.github.raw"}
    mock_response.text = fake_readme

    with patch("github_service.requests.get", return_value=mock_response) as mock_get:
        result = fetch_repository_readme("test-owner", "test-repo")

    mock_get.assert_called_once()
    assert len(result) == 4000