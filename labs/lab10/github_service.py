import base64
import os
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
README_LIMIT = 4000

class GitHubRepositoryNotFound(Exception):
    pass


class GitHubReadmeUnavailable(Exception):
    pass


class GitHubReadmeTooShort(Exception):
    pass


def fetch_repository_readme(owner: str, repo: str) -> str:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "lab10-portfolio",
    }
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"

    url = f"https://api.github.com/repos/{owner}/{repo}/readme"
    try:
        response = requests.get(url, headers=headers, timeout=10)
    except requests.RequestException as error:
        raise GitHubReadmeUnavailable("GitHub could not be reached.") from error

    if response.status_code == 404:
        raise GitHubRepositoryNotFound("Repository or README was not found.")
    if not response.ok:
        raise GitHubReadmeUnavailable("GitHub could not return the README.")

    content_type = response.headers.get("Content-Type", "")
    if "application/vnd.github.raw" in content_type:
        text = response.text
    elif "json" in content_type:
        try:
            readme_data = response.json()
            encoded = readme_data.get("content")
            text = base64.b64decode(encoded).decode("utf-8") if encoded else ""
        except (ValueError, UnicodeDecodeError):
            raise GitHubReadmeUnavailable("GitHub returned an unreadable README.")
    else:
        text = response.text

    text = text.strip()
    if len(text) < 20:
        raise GitHubReadmeTooShort("The repository README is shorter than 20 characters.")

    return text[:README_LIMIT]
