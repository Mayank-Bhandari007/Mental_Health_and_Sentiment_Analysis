import os
from datetime import datetime, timezone

import cv2
import numpy as np
from dotenv import load_dotenv
from flask import Flask, flash, jsonify, redirect, render_template, request, url_for
from flask_login import (
    LoginManager, UserMixin, current_user, login_required,
    login_user, logout_user
)
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

load_dotenv(
    dotenv_path=os.path.join(os.path.dirname(__file__), ".env"),
    override=True
)
from sqlalchemy.engine import make_url

db_url = os.getenv("DATABASE_URL")

print("Database configuration:")
print("Host:", make_url(db_url).host)
print("Port:", make_url(db_url).port)
print("Database:", make_url(db_url).database)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-only-change-this-key")
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URL",
    "mysql+pymysql://root:password@localhost/mental_wellness?charset=utf8mb4"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB image limit

db = SQLAlchemy(app)
csrf = CSRFProtect(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message_category = "info"

sentiment_analyzer = SentimentIntensityAnalyzer()


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    entries = db.relationship("WellnessEntry", backref="user", lazy=True,
                              cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class WellnessEntry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    entry_type = db.Column(db.String(20), nullable=False)  # text or face
    result_label = db.Column(db.String(80), nullable=False)
    score = db.Column(db.Float, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def classify_sentiment(text):
    """Return VADER sentiment label and compound score."""
    scores = sentiment_analyzer.polarity_scores(text)
    compound = scores["compound"]

    if compound >= 0.05:
        label = "Positive tone"
    elif compound <= -0.05:
        label = "Negative tone"
    else:
        label = "Neutral tone"

    return {"label": label, "score": round(compound, 3), "details": scores}


def analyze_face_bytes(image_bytes):
    """
    Analyze one temporary image frame.
    The image is not written to disk or stored in the database.
    DeepFace estimates visible expression categories; these are not emotions
    confirmed by the person and are not mental-health assessments.
    """
    try:
        from deepface import DeepFace
    except Exception as exc:
        raise RuntimeError(
            "DeepFace could not be imported. Check the installation instructions."
        ) from exc

    image_array = np.frombuffer(image_bytes, dtype=np.uint8)
    frame = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

    if frame is None:
        raise ValueError("The uploaded file is not a readable image.")

    detector = os.getenv("FACE_DETECTOR_BACKEND", "opencv")
    try:
        results = DeepFace.analyze(
            img_path=frame,
            actions=["emotion"],
            detector_backend=detector,
            enforce_detection=True,
            silent=True
        )
    except ValueError as exc:
        raise ValueError(
            "No face was detected. Try a clear, well-lit photo with your face visible."
        ) from exc
    except Exception as exc:
        raise RuntimeError(f"Facial-expression analysis failed: {exc}") from exc

    if isinstance(results, dict):
        results = [results]
    if not results:
        raise ValueError("No face was detected.")

    result = results[0]
    emotions = result.get("emotion", {})
    if not emotions:
        raise RuntimeError("The model did not return expression estimates.")

    ranked = sorted(emotions.items(), key=lambda item: item[1], reverse=True)
    dominant_label, dominant_score = ranked[0]
    return {
        "label": dominant_label.capitalize() + " expression estimate",
        "score": round(float(dominant_score), 2),
        "all_scores": {key: round(float(value), 2) for key, value in emotions.items()}
    }


def save_entry(entry_type, label, score=None):
    entry = WellnessEntry(
        user_id=current_user.id,
        entry_type=entry_type,
        result_label=label,
        score=score
    )
    db.session.add(entry)
    db.session.commit()


@app.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if len(username) < 3 or len(username) > 80:
            flash("Username must contain 3 to 80 characters.", "error")
        elif "@" not in email or len(email) > 160:
            flash("Please enter a valid email address.", "error")
        elif len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
        elif User.query.filter(
            (User.username == username) | (User.email == email)
        ).first():
            flash("That username or email is already registered.", "error")
        else:
            user = User(username=username, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Your account has been created.", "success")
            return redirect(url_for("dashboard"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        identity = request.form.get("identity", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter(
            (User.username == identity) | (User.email == identity.lower())
        ).first()

        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for("dashboard"))
        flash("Incorrect username/email or password.", "error")

    return render_template("login.html")


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))


@app.route("/dashboard")
@login_required
def dashboard():
    entries = (WellnessEntry.query
               .filter_by(user_id=current_user.id)
               .order_by(WellnessEntry.created_at.desc())
               .limit(20).all())
    return render_template("dashboard.html", entries=entries)


@app.route("/analyze-text", methods=["POST"])
@login_required
def analyze_text():
    text = request.form.get("journal_text", "").strip()
    consent = request.form.get("save_result") == "yes"

    if not text:
        flash("Please enter some text before analyzing.", "error")
        return redirect(url_for("dashboard"))
    if len(text) > 5000:
        flash("Please keep your entry under 5,000 characters.", "error")
        return redirect(url_for("dashboard"))

    result = classify_sentiment(text)
    if consent:
        save_entry("text", result["label"], result["score"])

    return render_template("text_result.html", result=result,
                           saved=consent)


@app.route("/analyze-face", methods=["POST"])
@login_required
def analyze_face():
    if "image" not in request.files:
        return jsonify({"error": "No image was provided."}), 400

    image_file = request.files["image"]
    if not image_file or not image_file.filename:
        return jsonify({"error": "Please choose or capture an image."}), 400

    # Validate using the decoded image, not just the filename.
    image_bytes = image_file.read()
    if not image_bytes or len(image_bytes) > 5 * 1024 * 1024:
        return jsonify({"error": "Image is empty or exceeds the 5 MB limit."}), 400

    try:
        result = analyze_face_bytes(image_bytes)
        if request.form.get("save_result") == "yes":
            save_entry("face", result["label"], result["score"])
        return jsonify(result)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 422
    except RuntimeError as exc:
        app.logger.exception("Face analysis error")
        return jsonify({"error": str(exc)}), 500


@app.route("/history")
@login_required
def history():
    entries = (WellnessEntry.query
               .filter_by(user_id=current_user.id)
               .order_by(WellnessEntry.created_at.desc()).all())
    return render_template("history.html", entries=entries)


@app.route("/delete-history", methods=["POST"])
@login_required
def delete_history():
    WellnessEntry.query.filter_by(user_id=current_user.id).delete()
    db.session.commit()
    flash("Your saved analysis history has been deleted.", "success")
    return redirect(url_for("history"))


@app.errorhandler(413)
def too_large(_error):
    return "Upload is too large. Maximum allowed size is 5 MB.", 413


with app.app_context():
    db.create_all()


if __name__ == "__main__":
    # Debug mode is for local development only. Do not use it in production.
    app.run(host="127.0.0.1", port=5000, debug=True)
