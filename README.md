# Mental Health and Sentiment Analysis System

A beginner-friendly Flask project demonstrating:
- Text sentiment estimation using VADER.
- Facial-expression category estimation using DeepFace.
- Live webcam snapshots and photo upload.
- MySQL storage for accounts and optional analysis history.
- User dashboard and history deletion.

> Responsible-use note: text sentiment and facial-expression models are imperfect estimates. They cannot diagnose mental-health conditions or reliably determine someone's inner emotional state. Do not use this application for clinical decisions, employee/student monitoring, or emergency detection.

## 1. Requirements

- Python 3.10 or 3.11 recommended.
- MySQL Server 8.x (or a compatible MySQL installation).
- A webcam for live camera check-ins.
- Windows, macOS, or Linux.
- Internet access during first-time Python package/model installation.

DeepFace uses machine-learning dependencies and may take time to install. CPU processing is supported; a GPU is optional.

## 2. Create the MySQL database

Open MySQL Workbench or the MySQL command line and run:

```sql
CREATE DATABASE mental_wellness
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;
```

Use a MySQL account with permission to create and modify tables in this database.

## 3. Create and activate a virtual environment

Open a terminal in this project folder.

### Windows PowerShell

```powershell
py -3.11 -m venv .venv
.venv\\Scripts\\Activate.ps1
```

If PowerShell blocks activation, you can use Command Prompt:

```bat
.venv\\Scripts\\activate.bat
```

### macOS / Linux

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

## 4. Install packages

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If DeepFace installation fails on your computer, install the remaining packages first:

```bash
pip install Flask Flask-SQLAlchemy Flask-Login Flask-WTF PyMySQL python-dotenv vaderSentiment opencv-python numpy Pillow
```

Then troubleshoot DeepFace separately using its official installation instructions. DeepFace/TensorFlow compatibility varies by operating system and Python version.

## 5. Configure environment variables

Copy `.env.example` to `.env`.

Windows:

```powershell
Copy-Item .env.example .env
```

macOS / Linux:

```bash
cp .env.example .env
```

Edit `.env` and replace `YOUR_MYSQL_PASSWORD` with your actual MySQL password. Replace the development secret with a long random secret.

Example:

```env
SECRET_KEY=put-a-long-random-secret-here
DATABASE_URL=mysql+pymysql://root:MyPassword@localhost/mental_wellness?charset=utf8mb4
FACE_DETECTOR_BACKEND=opencv
```

If your MySQL username is not `root`, change it in the connection URL. URL-encode special characters in the password (for example, `@` becomes `%40`).

## 6. Start the application

```bash
python app.py
```

Open this address in your browser:

http://127.0.0.1:5000

Register a user account and open the dashboard.

## 7. How to use the project

### Text analysis
1. Sign in.
2. Enter a journal note in the text box.
3. Choose whether you want to save the result.
4. Click **Analyze text**.
5. Review the VADER compound score and tone label.

VADER returns a compound score from -1 to +1. This is a text-tone score, not a mood or clinical score.

### Live camera
1. Open the dashboard in a modern browser.
2. Click **Start camera** and allow permission.
3. Wait for the preview.
4. Click **Analyze live frame** to send one still frame to Flask.
5. Click **Stop camera** when finished.

The camera feature uses browser `getUserMedia`, which works on `localhost` and secure HTTPS origins. It does not continuously stream or save video.

### Photo upload
1. Choose a JPG, PNG, or WebP photo.
2. Click **Analyze uploaded photo**.
3. The server analyzes the image in memory and returns the model's expression estimates.

The image is not written to the uploads folder or saved in the database.

### History
Analysis results are stored only when the user checks the relevant save option. Visit History to review or delete saved entries.

## 8. Folder structure

```text
mental_health_sentiment_monitor/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── register.html
│   ├── login.html
│   ├── dashboard.html
│   ├── text_result.html
│   └── history.html
└── static/
    ├── css/
    │   └── style.css
    └── js/
        └── camera.js
```

## 9. Beginner explanation of important files

- `app.py`: Flask routes, database models, login, text analysis and image-analysis endpoint.
- `templates/`: HTML pages rendered by Flask.
- `static/css/style.css`: visual design and responsive layout.
- `static/js/camera.js`: asks browser permission, captures a single frame, and sends it to Flask.
- `requirements.txt`: Python libraries needed by the project.
- `.env`: private settings such as database password and Flask secret key. Never upload this file to GitHub.

## 10. Important limitations and next improvements

1. DeepFace's emotion model predicts expression categories from visible facial patterns. Its output is not a reliable measure of a person's internal emotional state.
2. VADER is designed for general English text and can misunderstand sarcasm, slang, mixed languages, and context.
3. This starter saves only labels and scores, not journal text or images. Consider adding explicit consent and a clear retention policy before storing more sensitive information.
4. For a public deployment, turn off Flask debug mode, use HTTPS, configure secure cookies, add rate limiting, and review database access controls.
5. Add automated tests, password-reset flows, stronger account protections, and database migrations before production use.
6. Do not interpret a negative sentiment or expression label as evidence of depression, anxiety, or risk.

## 11. Troubleshooting

### MySQL connection error
- Confirm the MySQL service is running.
- Confirm the database `mental_wellness` exists.
- Check username, password, host and port in `.env`.
- Ensure the MySQL user has database permissions.

### Camera permission error
- Use `http://127.0.0.1:5000` or HTTPS.
- Allow camera access in browser settings.
- Close other apps that may be using the webcam.

### No face detected
- Use a clear, well-lit image with one face visible.
- Keep the face unobstructed and within the frame.
- Try a different detector backend if required.

### DeepFace first-run delay
The first analysis may download model weights and initialize the ML runtime. Allow time and check terminal output. A CPU-only computer may process frames slowly.

### CSRF error
Reload the page and submit again. Do not remove CSRF protection from a deployed application.
