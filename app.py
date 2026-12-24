from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    send_file
)

from functools import wraps
from werkzeug.security import check_password_hash
from werkzeug.utils import secure_filename

import os
import uuid
import json

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from io import BytesIO

from database import (
    init_db,
    get_db_connection,
    save_resume,
    get_user_resumes,
    get_resume_by_id,
    delete_resume,
    get_all_users,
    get_all_resumes
)

from auth import register_user, authenticate_user
from resume_parser import parse_resume
from skill_extractor import extract_skills
from scoring import calculate_scores


# =====================================
# FLASK CONFIGURATION
# =====================================

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]

app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

app.config["UPLOAD_FOLDER"] = "uploads"

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SECURE"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)


# =====================================
# ADMIN SECURITY DECORATOR
# =====================================

def admin_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if not session.get("admin_authenticated"):
            return redirect(url_for("admin_login"))

        return function(*args, **kwargs)

    return wrapper


# =====================================
# FILE VALIDATION
# =====================================

def allowed_file(filename):

    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


# =====================================
# INITIALIZE DATABASE
# =====================================

init_db()


# =====================================
# HOME PAGE
# =====================================

@app.route("/")
def home():

    return render_template("index.html")


# =====================================
# USER REGISTRATION
# =====================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if len(password) < 8:

            flash(
                "Password must contain at least 8 characters.",
                "error"
            )

            return redirect(url_for("register"))

        success, message = register_user(
            name,
            email,
            password
        )

        if success:

            flash(message, "success")

            return redirect(url_for("login"))

        flash(message, "error")

    return render_template("register.html")


# =====================================
# NORMAL USER LOGIN
# =====================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        user = authenticate_user(email, password)

        if user:

            session.clear()

            session["user_id"] = user["id"]
            session["user_name"] = user["name"]

            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")


# =====================================
# USER DASHBOARD
# =====================================

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template(
        "dashboard.html",
        name=session["user_name"]
    )


# =====================================
# USER LOGOUT
# =====================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("home"))


# =====================================
# RESUME RESULTS
# =====================================

@app.route("/results")
def results():

    if "user_id" not in session:
        return redirect(url_for("login"))

    resume_result = session.get("resume_result")

    if not resume_result:

        flash("Please upload a resume first.", "error")

        return redirect(url_for("upload_resume"))

    return render_template(
        "results.html",
        result=resume_result
    )


# =====================================
# RESUME HISTORY
# =====================================

@app.route("/history")
def history():

    if "user_id" not in session:
        return redirect(url_for("login"))

    search = request.args.get("search", "").strip()

    sort = request.args.get("sort", "newest")

    if sort not in ["newest", "oldest"]:
        sort = "newest"

    resumes = get_user_resumes(
        session["user_id"],
        search,
        sort
    )

    return render_template(
        "history.html",
        resumes=resumes,
        search=search,
        sort=sort
    )


# =====================================
# INDIVIDUAL RESUME DETAILS
# =====================================

@app.route("/resume/<int:resume_id>")
def resume_details(resume_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    resume = get_resume_by_id(
        resume_id,
        session["user_id"]
    )

    if resume is None:

        flash("Resume not found.", "error")

        return redirect(url_for("history"))

    resume = dict(resume)

    resume["skills_list"] = json.loads(
        resume["skills"] or "[]"
    )

    return render_template(
        "resume_details.html",
        resume=resume
    )


# =====================================
# DOWNLOAD RESUME ANALYSIS AS PDF
# =====================================

@app.route("/download_resume_pdf/<int:resume_id>")
def download_resume_pdf(resume_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    resume = get_resume_by_id(
        resume_id,
        session["user_id"]
    )

    if resume is None:

        flash("Resume not found.", "error")

        return redirect(url_for("history"))

    resume = dict(resume)

    pdf_buffer = BytesIO()

    pdf = canvas.Canvas(
        pdf_buffer,
        pagesize=A4
    )

    width, height = A4

    y = height - 50

    pdf.setFont("Helvetica-Bold", 20)

    pdf.drawString(
        50,
        y,
        "TalentAI Resume Analysis"
    )

    y -= 45

    pdf.setFont("Helvetica-Bold", 13)

    pdf.drawString(
        50,
        y,
        "Candidate Details"
    )

    y -= 25

    pdf.setFont("Helvetica", 11)

    details = [
        ("Candidate Name", resume.get("candidate_name", "Not available")),
        ("Email", resume.get("email", "Not available")),
        ("Phone", resume.get("phone", "Not available")),
        ("Skills", resume.get("skills", "Not available")),
        ("Impact Score", resume.get("impact_score", "Not available")),
        ("Brevity Score", resume.get("brevity_score", "Not available")),
        ("Style Score", resume.get("style_score", "Not available")),
        ("Soft Skills Score", resume.get("soft_skills_score", "Not available"))
    ]

    for label, value in details:

        pdf.drawString(
            50,
            y,
            f"{label}: {value}"
        )

        y -= 22

        if y < 60:

            pdf.showPage()

            pdf.setFont("Helvetica", 11)

            y = height - 50

    pdf.save()

    pdf_buffer.seek(0)

    return send_file(
        pdf_buffer,
        as_attachment=True,
        download_name="TalentAI_Resume_Analysis.pdf",
        mimetype="application/pdf"
    )


# =====================================
# DELETE RESUME
# =====================================

@app.route("/delete_resume/<int:resume_id>", methods=["POST"])
def delete_resume_route(resume_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    resume = get_resume_by_id(
        resume_id,
        session["user_id"]
    )

    if resume is None:

        flash("Resume not found.", "error")

        return redirect(url_for("history"))

    filename = os.path.basename(resume["filename"])

    file_path = os.path.join(
        app.config["UPLOAD_FOLDER"],
        filename
    )

    delete_resume(
        resume_id,
        session["user_id"]
    )

    if os.path.isfile(file_path):
        os.remove(file_path)

    flash(
        "Resume deleted successfully.",
        "success"
    )

    return redirect(url_for("history"))


# =====================================
# UPLOAD RESUME
# =====================================

@app.route("/upload", methods=["GET", "POST"])
def upload_resume():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        if "resume" not in request.files:

            flash("Please select a resume.", "error")

            return redirect(url_for("upload_resume"))

        file = request.files["resume"]

        if file.filename == "":

            flash("No file selected.", "error")

            return redirect(url_for("upload_resume"))

        if not allowed_file(file.filename):

            flash(
                "Only PDF, DOCX and TXT files are allowed.",
                "error"
            )

            return redirect(url_for("upload_resume"))

        filename = secure_filename(file.filename)

        if not filename:

            flash("Invalid filename.", "error")

            return redirect(url_for("upload_resume"))

        extension = filename.rsplit(".", 1)[1].lower()

        unique_filename = f"{uuid.uuid4().hex}.{extension}"

        save_path = os.path.join(
            app.config["UPLOAD_FOLDER"],
            unique_filename
        )

        file.save(save_path)

        resume_data = parse_resume(save_path)

        skills = extract_skills(
            resume_data["resume_text"]
        )

        scores = calculate_scores(
            resume_data["resume_text"],
            skills
        )

        session["resume_result"] = {
            "name": resume_data["name"],
            "email": resume_data["email"],
            "phone": resume_data["phone"],
            "skills": skills,
            "scores": scores
        }

        save_resume(
            session["user_id"],
            unique_filename,
            resume_data["name"],
            resume_data["email"],
            resume_data["phone"],
            json.dumps(skills),
            scores
        )

        flash(
            "Resume uploaded and processed successfully!",
            "success"
        )

        return redirect(url_for("results"))

    return render_template("upload.html")


# =====================================
# ADMIN LOGIN
# =====================================

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():

    if session.get("admin_authenticated"):

        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip()

        password = request.form.get(
            "password", ""
        )

        admin_username = os.environ.get(
            "ADMIN_USERNAME", ""
        )

        admin_password_hash = os.environ.get(
            "ADMIN_PASSWORD_HASH", ""
        )

        if (
            admin_username
            and admin_password_hash
            and username == admin_username
            and check_password_hash(
                admin_password_hash,
                password
            )
        ):

            session.clear()

            session["admin_authenticated"] = True

            session["admin_username"] = username

            return redirect(url_for("admin_dashboard"))

        flash(
            "Invalid admin username or password.",
            "error"
        )

    return render_template("admin_login.html")


# =====================================
# ADMIN DASHBOARD
# =====================================

@app.route("/admin")
@admin_required
def admin_dashboard():

    conn = get_db_connection()

    try:

        total_users = conn.execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]

        total_resumes = conn.execute(
            "SELECT COUNT(*) FROM resumes"
        ).fetchone()[0]

    finally:
        conn.close()

    return render_template(
        "admin_dashboard.html",
        total_users=total_users,
        total_resumes=total_resumes,
        total_analyses=total_resumes
    )


# =====================================
# ADMIN USERS
# =====================================

@app.route("/admin/users")
@admin_required
def admin_users():

    users = get_all_users()

    return render_template(
        "admin_users.html",
        users=users
    )


# =====================================
# ADMIN RESUMES
# =====================================

@app.route("/admin/resumes")
@admin_required
def admin_resumes():

    resumes = get_all_resumes()

    return render_template(
        "admin_resumes.html",
        resumes=resumes
    )


# =====================================
# ADMIN INDIVIDUAL RESUME DETAILS
# =====================================

@app.route("/admin/resume/<int:resume_id>")
@admin_required
def admin_view_resume(resume_id):

    conn = get_db_connection()

    try:

        resume = conn.execute(
            """
            SELECT *
            FROM resumes
            WHERE id = ?
            """,
            (resume_id,)
        ).fetchone()

    finally:
        conn.close()

    if not resume:
        return "Resume not found", 404

    return render_template(
        "admin_resume_details.html",
        resume=resume
    )


# =====================================
# ADMIN LOGOUT
# =====================================

@app.route("/admin/logout", methods=["POST"])
@admin_required
def admin_logout():

    session.clear()

    flash(
        "Admin logged out successfully.",
        "success"
    )

    return redirect(url_for("admin_login"))


# =====================================
# RUN APPLICATION
# =====================================

if __name__ == "__main__":

    app.run(debug=True)