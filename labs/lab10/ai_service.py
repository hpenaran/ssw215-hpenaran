import os
import uuid
from pathlib import Path
from typing import Literal, Optional

from dotenv import load_dotenv
from openai import APIConnectionError, APIStatusError, OpenAI
from pydantic import BaseModel, Field

load_dotenv(Path(__file__).resolve().parent / ".env")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None


class ProjectDetails(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    summary: str = Field(min_length=1)
    technologies: list[str] = Field(min_length=1)


class GitHubDraft(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    summary: str = Field(min_length=1)
    technologies: list[str] = Field(min_length=1)
    difficulty: Literal["Beginner", "Intermediate", "Advanced"]


class ProjectExtractionRefused(Exception):
    pass


class ProjectExtractionUnavailable(Exception):
    pass


# Each session keeps both the latest draft and the complete provider history.
draft_sessions = {}


def extract_project_details(notes: str) -> ProjectDetails:
    if client is None:
        raise ProjectExtractionUnavailable("The AI provider is not configured.")

    try:
        completion = client.chat.completions.parse(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Turn the project notes into a concise project title, a "
                        "summary of one or two sentences, and a list of technologies. "
                        "Only include technologies supported by the notes."
                    ),
                },
                {"role": "user", "content": notes},
            ],
            response_format=ProjectDetails,
            temperature=0.1,
        )
    except (APIConnectionError, APIStatusError) as error:
        raise ProjectExtractionUnavailable("The AI provider is unavailable.") from error

    message = completion.choices[0].message
    if message.refusal:
        raise ProjectExtractionRefused("The AI provider refused this request.")
    if message.parsed is None:
        raise ProjectExtractionUnavailable("The AI provider returned no project details.")

    return message.parsed


def _parse_github_draft(messages: list[dict]) -> GitHubDraft:
    if client is None:
        raise ProjectExtractionUnavailable("The AI provider is not configured.")

    try:
        completion = client.chat.completions.parse(
            model="gpt-4o-mini",
            messages=messages,
            response_format=GitHubDraft,
            temperature=0.1,
        )
    except (APIConnectionError, APIStatusError) as error:
        raise ProjectExtractionUnavailable("The AI provider is unavailable.") from error

    message = completion.choices[0].message
    if message.refusal:
        raise ProjectExtractionRefused("The AI provider refused this request.")
    if message.parsed is None:
        raise ProjectExtractionUnavailable("The AI provider returned no draft.")

    return message.parsed


def start_github_draft(readme_text: str) -> tuple[str, GitHubDraft]:
    system_message = {
        "role": "system",
        "content": (
            "Create a portfolio project draft from the repository README. "
            "Return a short title, a summary of one or two sentences, "
            "technologies as a list of strings, and a difficulty of exactly "
            "Beginner, Intermediate, or Advanced."
        ),
    }
    user_message = {
        "role": "user",
        "content": f"Repository README:\n\n{readme_text}",
    }
    history = [system_message, user_message]
    draft = _parse_github_draft(history)
    session_id = str(uuid.uuid4())
    history.append({"role": "assistant", "content": draft.model_dump_json()})
    draft_sessions[session_id] = {"draft": draft, "history": history}
    return session_id, draft


def refine_github_draft(session_id: str, feedback: str) -> Optional[GitHubDraft]:
    session = draft_sessions.get(session_id)
    if session is None:
        return None

    feedback_message = {
        "role": "user",
        "content": (
            f"Update the draft using this feedback: {feedback}\n"
            f"Keep the approved four-field shape. Previous draft: "
            f"{session['draft'].model_dump_json()}"
        ),
    }
    history = list(session["history"])
    history.append(feedback_message)
    draft = _parse_github_draft(history)
    history.append({"role": "assistant", "content": draft.model_dump_json()})
    session["draft"] = draft
    session["history"] = history
    return draft


def refine_github_draft_blind(session_id: str, feedback: str) -> Optional[GitHubDraft]:
    if session_id not in draft_sessions:
        return None

    return _parse_github_draft([{"role": "user", "content": feedback}])
