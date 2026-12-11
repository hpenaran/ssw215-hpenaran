# FINAL REPORT

## 1. Project Overview & Repository Link

**Project Title: DevFolio**

DevFolio is a personal project tracker and developer portfolio that helps software developers organize projects, document development progress, and showcase their work. It allows users to manage project information, maintain an update history, and use AI to transform rough project updates into polished, professional descriptions.

**GitHub Repository:** https://github.com/hpenaran/ssw215-hpenaran

## 2. System Architecture & Tech Stack

DevFolio uses a three-tier architecture with an external AI service integrated into the backend.

- **Frontend:** HTML, CSS, and JavaScript handle the user interface, project management forms, dashboard, and AI-generated update previews.
- **Backend:** Python and Flask handle REST API routes, application logic, input validation, and communication between the frontend, database, and AI service.
- **Database:** SQLite stores project information, updates, screenshots, and technology associations.
- **AI Service:** The OpenAI API processes rough project updates and returns structured responses validated using Pydantic.

**Architecture Workflow:**

Frontend (HTML/CSS/JavaScript)  
↓ HTTP Requests and JSON Responses  
Flask Backend (Python REST API)  
↓  
├── SQLite Database (Project and Update Storage)  
└── OpenAI API (AI Update Polishing)  
　　　　↓  
　 Pydantic Validation  
　　　　↓  
　 Frontend Review and Approval

**Database Tables:**
- `projects`: Stores project information.
- `updates`: Stores original and accepted polished updates.
- `project_screenshots`: Stores project screenshot references.
- `project_technologies`: Stores project technology associations.

The database is stored in `instance/portfolio.db`, with related records connected through foreign keys.

## 3. Key Features & API Summary

**Core Features:**
- Create, view, edit, and delete projects.
- Add project descriptions, GitHub links, technologies, and screenshots.
- Track project status and development progress.
- Document project updates and maintain update history.
- Use AI to polish rough project updates into structured content.
- Review AI-generated titles, descriptions, and key points before saving.
- Display project activity through the portfolio interface.

**REST API Endpoints:**

| HTTP Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/projects` | Retrieve all projects |
| POST | `/api/projects` | Create a project |
| GET | `/api/projects/<project_id>` | Retrieve a specific project |
| PUT | `/api/projects/<project_id>` | Update a project |
| DELETE | `/api/projects/<project_id>` | Delete a project |
| GET | `/api/projects/<project_id>/updates` | Retrieve project updates |
| POST | `/api/projects/<project_id>/updates` | Create a project update |
| PUT | `/api/projects/<project_id>/updates/<update_id>` | Update an existing update |
| DELETE | `/api/projects/<project_id>/updates/<update_id>` | Delete an update |
| GET | `/api/activity` | Retrieve project activity |
| POST | `/api/projects/<project_id>/updates/polish` | Generate a polished update using AI |

The API uses appropriate HTTP status codes, including 200 for successful requests, 201 for created resources, 204 for successful deletions, 400 for invalid input, and 404 for missing resources. The AI endpoint also handles provider and configuration errors.

## 4. How to Run Locally

**Step 1: Clone the Repository**

Clone the GitHub repository and open a terminal in the `projects/sprint3` directory.

**Step 2: Create a Virtual Environment**

For Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

For macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Step 3: Install Dependencies**

```bash
python -m pip install -r requirements.txt
```

**Step 4: Configure Environment Variables**

Create a `.env` file using `.env.example`:

```powershell
Copy-Item .env.example .env
```

Add your own OpenAI API key:

```env
OPENAI_API_KEY=your_key_here
```

Never commit your `.env` file because it contains a private API key.

**Step 5: Initialize the Database**

The application automatically creates the required `instance` directory and initializes the SQLite database when the application starts.

**Step 6: Run the Application**

```bash
python app.py
```

**Step 7: Open DevFolio**

Navigate to:

`http://localhost:5000`

Create a project, enter a rough project update, click **Polish Update**, review the generated content, and click **Confirm & Save Update** to add it to the project's history.

## 5. AI-Assisted Engineering Reflection

**What Worked Well:**

AI coding assistants helped accelerate development by generating backend structures, assisting with Flask API implementation, creating Pydantic schemas, and helping integrate the OpenAI API. They were especially useful for scaffolding code, troubleshooting errors, and improving existing functionality. This allowed me to spend more time understanding how the different components connected instead of writing every section entirely from scratch.

**What AI Got Wrong & How I Caught It:**

Some AI-generated suggestions did not fully account for my existing project structure or how the frontend and backend interacted. I caught these issues by reviewing code changes, inspecting the existing implementation, and manually testing the application. For example, during the Sprint 3 integration, I identified that the existing update-polishing functionality was still using placeholder text rather than an actual AI response. I replaced it with the OpenAI integration and verified that the generated content appeared correctly for review before saving.

**Evolution from Lab/Sprint 1:**

DevFolio evolved from an initial basic web application into a full-stack developer portfolio with persistent database storage, project management functionality, REST API endpoints, and generative AI integration. Throughout the sprints, I expanded the original lab templates into an application with its own workflow, architecture, and features. This project helped me understand how to combine frontend development, backend engineering, database management, and AI integration into one functional application.