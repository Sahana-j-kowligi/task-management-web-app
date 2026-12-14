# TaskFlow – Task Management Web Application

A full-stack task management app built with Python, Flask, SQLite and vanilla JavaScript. Organize work, set priorities and due dates, and track progress on a Kanban board.

## Features
- User registration and sign-in with securely hashed passwords.
- Private task data scoped to each account.
- Create, edit and delete tasks.
- Set low, medium or high priority and optional due dates.
- Track tasks across To do, In progress and Completed.
- Drag and drop tasks between Kanban columns.
- Search tasks and filter by priority.
- Dashboard statistics and overdue task indicators.
- JSON REST API for task operations.
- CSRF protection for form and API requests.

## Technology stack
- Backend: Python and Flask
- ORM/database: Flask-SQLAlchemy and SQLite
- Authentication: Flask-Login and Werkzeug password hashing
- Request protection: Flask-WTF CSRF protection
- Frontend: HTML, CSS and vanilla JavaScript

## Run locally
1. Install Python 3.10 or later.
2. Clone this repository and open its folder in PowerShell or a terminal.
3. Create and activate a virtual environment.

   **Windows PowerShell**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   **macOS/Linux**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

4. Install dependencies: `pip install -r requirements.txt`
5. Start the app: `python app.py`
6. Open http://127.0.0.1:5000 and create an account.

The SQLite database is created automatically in the local `instance/` directory. It is excluded from Git.

## API endpoints
| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/tasks` | List the signed-in user's tasks |
| POST | `/api/tasks` | Create a task |
| PATCH | `/api/tasks/<id>` | Update task details or status |
| DELETE | `/api/tasks/<id>` | Delete a task |

API requests require an authenticated session and a CSRF token in the `X-CSRFToken` header.

## Security notes
- Passwords are stored as password hashes, not plaintext.
- Task queries are scoped to the signed-in user.
- CSRF protection is enabled.
- The Flask development server and fallback secret key are for local learning only. Set a strong `SECRET_KEY` environment variable and use a production WSGI server before deployment.

## Project structure
```text
task-management-web-app/
├── app.py
├── requirements.txt
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   └── dashboard.html
└── static/
    ├── app.js
    └── style.css
```

## Future improvements
- Automated tests and CI.
- Task labels and recurring tasks.
- Pagination and calendar view.
- PostgreSQL deployment.
