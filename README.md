# Shubham Vishvakarma — Portfolio

A responsive personal portfolio built with semantic HTML, custom CSS, vanilla JavaScript, Flask, and SQLite. The contact form submits to Flask and stores validated messages in a private SQLite database.

## Project structure

```text
portfolio-website/
├── app.py                     # Flask routes, validation, rate limit, security headers
├── database.py                # SQLite initialization and parameterized inserts
├── requirements.txt           # External Python package dependencies
├── .env.example               # Example environment configuration
├── .gitignore
├── README.md
├── instance/
│   └── .gitkeep               # Database file is created here at runtime
├── templates/
│   └── index.html             # Portfolio page
└── static/
    ├── css/
    │   └── style.css          # Responsive design and accessible motion settings
    └── js/
        └── script.js          # Mobile navigation and contact form integration
```

## Run locally

Open this folder in VS Code, then open a terminal in the project directory.

Create a virtual environment:

```powershell
py -m venv .venv
```

Activate it in PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell prevents activation, use the VS Code Command Prompt terminal and run:

```cmd
.venv\Scripts\activate.bat
```

Install dependencies and start the application:

```powershell
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python app.py
```

The site is available at <http://127.0.0.1:5000>. The copied `.env` file is a configuration reference; this app does not load it automatically. Set environment variables in the terminal or your hosting dashboard. For local PowerShell, set a private key before starting the server:

```powershell
$env:SECRET_KEY = [guid]::NewGuid().ToString()
python app.py
```

The SQLite database is initialized automatically at `instance/portfolio.sqlite3`. Set `DATABASE_PATH` to choose another location.

## Test the contact form

Submit the form in the browser with a name, valid email address, and message. A success notice appears only after the server confirms the insert. Blank and invalid fields are checked in the browser and again by Flask. A request can also be tested from PowerShell:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:5000/api/contact `
  -Method Post -ContentType 'application/json' `
  -Body '{"name":"Test Visitor","email":"visitor@example.com","message":"Hello from a local test.","website":""}'
```

For invalid-input testing, change the email to an invalid value; the API responds with HTTP 400 and a JSON error. To verify a saved record locally, inspect the SQLite file with a SQLite viewer. There is intentionally no public route for reading submissions.

The form uses an empty honeypot field and permits up to five submissions per IP address in a 15-minute window per application process. The in-memory limit resets when the process restarts and is not shared across multiple workers; use a shared rate-limit store if deploying multiple instances or workers.

## Configuration and privacy

Set `SECRET_KEY` to a long, unique random value in the hosting environment. Do not commit `.env` or real credentials. `DATABASE_PATH` defaults to the `instance` directory. Contact submissions, including names, email addresses, and messages, are stored in SQLite so Shubham can respond; they are not publicly displayed.

## Deploy to PythonAnywhere

1. Create a PythonAnywhere account and a **Manual configuration** web app using one of the Python versions offered for your account.
2. Upload `portfolio_deploy.zip` and extract its contents into `/home/USERNAME/mysite` (replace `USERNAME` with your PythonAnywhere username). The archive contains the app files at its root.
3. Open a PythonAnywhere Bash console, create a virtual environment using the same Python version as the web app, and install the requirements. For example, replace `3.12` with your selected version:

   ```bash
   cd /home/USERNAME/mysite
   python3.12 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

4. In the **Web** tab, set the virtualenv path to `/home/USERNAME/mysite/.venv`.
5. In the **Web** tab, open the WSGI configuration file, replace its contents with the snippet below, and save it. Replace `USERNAME` in the path with your account username:

   ```python
   import sys

   project_home = "/home/USERNAME/mysite"
   if project_home not in sys.path:
       sys.path.insert(0, project_home)

   from app import app as application
   ```

6. Click **Reload** in the Web tab and open your PythonAnywhere web app URL. The application creates `instance/portfolio.sqlite3` automatically. Keep the `instance` directory writable by your account to save contact messages.
7. Test the contact form and review errors in the PythonAnywhere **Web → Log files** page.

The WSGI server imports `application`; `app.run()` is only used for local development and explicitly has debug disabled. The SQLite database is not included in the ZIP. Keep your database and any backups private. The application is prepared for deployment; it has not been deployed.
