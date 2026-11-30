import json
from pathlib import Path

from flask import Flask, jsonify, render_template, request
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

from ai_service import (
    ProjectExtractionRefused,
    ProjectExtractionUnavailable,
    extract_project_details,
    start_github_draft,
    refine_github_draft,
    refine_github_draft_blind,
    draft_sessions,
)
from github_service import (
    GitHubReadmeTooShort,
    GitHubRepositoryNotFound,
    GitHubReadmeUnavailable,
    fetch_repository_readme,
)

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///portfolio.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


class Author(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    projects = db.relationship("Project", backref="author")


class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False, unique=True)
    description = db.Column(db.Text, nullable=False, default="")
    summary = db.Column(db.Text, nullable=False, default="")
    technologies = db.Column(db.Text, nullable=False, default="")
    difficulty = db.Column(db.String(20), nullable=False, default="Beginner")
    likes = db.Column(db.Integer, nullable=False, default=0)
    author_id = db.Column(db.Integer, db.ForeignKey("author.id"), nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "summary": self.summary,
            "technologies": self.technologies,
            "difficulty": self.difficulty,
            "likes": self.likes,
            "author_id": self.author_id,
            "author_name": self.author.name,
        }


def init_seed_data():
    if db.session.query(Project.id).first() is not None:
        return

    seed_file = Path(__file__).resolve().parent / "projects_seed.json"
    with seed_file.open("r", encoding="utf-8") as projects_file:
        seed_projects = json.load(projects_file)

    author = Author(name="Henry Penaranda")
    db.session.add(author)
    for project in seed_projects:
        db.session.add(
            Project(
                id=project["id"],
                title=project["title"],
                description=project["description"],
                likes=project["likes"],
                author=author,
            )
        )
    db.session.commit()


@app.route("/")
def index():
    projects = Project.query.all()
    return render_template("index.html", projects=projects)


@app.get("/api/projects")
def get_projects():
    projects = Project.query.all()
    return jsonify([project.to_dict() for project in projects])


@app.post("/api/projects")
def create_project():
    data = request.get_json(silent=True)
    title = data.get("title") if isinstance(data, dict) else None
    if not isinstance(title, str) or not title.strip():
        return jsonify({"error": "A non-empty title is required"}), 400

    title = title.strip()
    if len(title) > 120:
        return jsonify({"error": "The title must be 120 characters or fewer"}), 400

    author = Author.query.filter_by(name="Henry Penaranda").first()
    if author is None:
        return jsonify({"error": "Project author is not available"}), 500

    project = Project(title=title, description="", likes=0, author=author)
    db.session.add(project)
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"error": "Could not create project; the title must be unique"}), 400

    return jsonify(project.to_dict()), 201


@app.post("/api/projects/smart")
def create_smart_project():
    data = request.get_json(silent=True)
    notes = data.get("notes") if isinstance(data, dict) else None
    if not isinstance(notes, str) or len(notes.strip()) < 20:
        return jsonify({"error": "At least 20 characters of notes are required"}), 400

    try:
        details = extract_project_details(notes.strip())
    except ProjectExtractionRefused:
        return jsonify({"error": "The project notes were refused"}), 422
    except ProjectExtractionUnavailable:
        return jsonify({"error": "The AI provider is unavailable"}), 503

    author = Author.query.filter_by(name="Henry Penaranda").first()
    if author is None:
        return jsonify({"error": "Project author is not available"}), 500

    summary = details.summary.strip()
    project = Project(
        title=details.title.strip(),
        description=summary,
        summary=summary,
        technologies=", ".join(technology.strip() for technology in details.technologies),
        likes=0,
        author=author,
    )
    db.session.add(project)
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"error": "Could not create project; the title must be unique"}), 400

    return jsonify(project.to_dict()), 201


@app.post("/api/projects/git-start")
def start_github_project():
    data = request.get_json(silent=True)
    owner = data.get("owner") if isinstance(data, dict) else None
    repo = data.get("repo") if isinstance(data, dict) else None
    if not isinstance(owner, str) or not owner.strip():
        return jsonify({"error": "A repository owner is required"}), 400
    if not isinstance(repo, str) or not repo.strip():
        return jsonify({"error": "A repository name is required"}), 400

    try:
        readme_text = fetch_repository_readme(owner.strip(), repo.strip())
    except GitHubRepositoryNotFound:
        return jsonify({"error": "Repository or README not found"}), 404
    except GitHubReadmeTooShort:
        return jsonify({"error": "The repository README is shorter than 20 characters"}), 400
    except GitHubReadmeUnavailable:
        return jsonify({"error": "GitHub could not be reached"}), 503

    try:
        session_id, draft = start_github_draft(readme_text)
    except ProjectExtractionRefused:
        return jsonify({"error": "The project draft was refused"}), 422
    except ProjectExtractionUnavailable:
        return jsonify({"error": "The AI provider is unavailable"}), 503

    return jsonify({"session_id": session_id, "draft": draft.model_dump()}), 201


@app.post("/api/projects/git-refine")
def refine_github_project():
    data = request.get_json(silent=True)
    session_id = data.get("session_id") if isinstance(data, dict) else None
    feedback = data.get("feedback") if isinstance(data, dict) else None
    if not isinstance(session_id, str) or not session_id:
        return jsonify({"error": "A session_id is required"}), 400
    if not isinstance(feedback, str) or not feedback.strip():
        return jsonify({"error": "Feedback is required"}), 400

    try:
        draft = refine_github_draft(session_id, feedback.strip())
    except ProjectExtractionRefused:
        return jsonify({"error": "The project draft was refused"}), 422
    except ProjectExtractionUnavailable:
        return jsonify({"error": "The AI provider is unavailable"}), 503

    if draft is None:
        return jsonify({"error": "Draft session not found"}), 404

    return jsonify(draft.model_dump()), 200


@app.post("/api/projects/git-refine-blind")
def refine_github_project_blind():
    data = request.get_json(silent=True)
    session_id = data.get("session_id") if isinstance(data, dict) else None
    feedback = data.get("feedback") if isinstance(data, dict) else None
    if not isinstance(session_id, str) or not session_id:
        return jsonify({"error": "A session_id is required"}), 400
    if session_id not in draft_sessions:
        return jsonify({"error": "Draft session not found"}), 404
    if not isinstance(feedback, str) or not feedback.strip():
        return jsonify({"error": "Feedback is required"}), 400

    try:
        draft = refine_github_draft_blind(session_id, feedback.strip())
    except ProjectExtractionRefused:
        return jsonify({"error": "The project draft was refused"}), 422
    except ProjectExtractionUnavailable:
        return jsonify({"error": "The AI provider is unavailable"}), 503

    if draft is None:
        return jsonify({"error": "Draft session not found"}), 404

    return jsonify(draft.model_dump()), 200


@app.post("/api/projects/git-commit")
def commit_github_project():
    data = request.get_json(silent=True)
    session_id = data.get("session_id") if isinstance(data, dict) else None
    if not isinstance(session_id, str) or not session_id:
        return jsonify({"error": "A session_id is required"}), 400

    session = draft_sessions.get(session_id)
    if session is None:
        return jsonify({"error": "Draft session not found"}), 404

    draft = session["draft"]
    author = Author.query.filter_by(name="Henry Penaranda").first()
    if author is None:
        return jsonify({"error": "Project author is not available"}), 500

    summary = draft.summary.strip()
    project = Project(
        title=draft.title.strip(),
        description=summary,
        summary=summary,
        technologies=", ".join(technology.strip() for technology in draft.technologies),
        difficulty=draft.difficulty,
        likes=0,
        author=author,
    )
    db.session.add(project)
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"error": "Could not create project; the title must be unique"}), 400

    draft_sessions.pop(session_id, None)
    return jsonify(project.to_dict()), 201


@app.post("/api/projects/<int:project_id>/upvote")
def upvote_project(project_id):
    project = db.session.get(Project, project_id)
    if project is None:
        return jsonify({"error": "Project not found"}), 404

    project.likes += 1
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"error": "Could not update project"}), 400

    return jsonify({"project_id": project_id, "likes": project.likes})


Path(app.instance_path).mkdir(parents=True, exist_ok=True)
with app.app_context():
    db.create_all()
    project_columns = {
        column["name"] for column in inspect(db.engine).get_columns("project")
    }
    if "difficulty" not in project_columns:
        with db.engine.begin() as connection:
            connection.execute(
                text(
                    "ALTER TABLE project ADD COLUMN difficulty "
                    "VARCHAR(20) NOT NULL DEFAULT 'Beginner'"
                )
            )
    init_seed_data()


if __name__ == "__main__":
    app.run(debug=True)
