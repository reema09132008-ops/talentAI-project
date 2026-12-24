import sqlite3
import os

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"

INSTANCE_DIR.mkdir(exist_ok=True)

DATABASE = INSTANCE_DIR / "talentai.db"


def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS resumes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            candidate_name TEXT,
            email TEXT,
            phone TEXT,
            skills TEXT,
            impact_score INTEGER,
            brevity_score INTEGER,
            style_score INTEGER,
            soft_skills_score INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    conn.commit()
    conn.close()


def create_user(name, email, password):
    conn = get_db_connection()

    try:
        conn.execute(
            """
            INSERT INTO users (name, email, password)
            VALUES (?, ?, ?)
            """,
            (name, email, password)
        )

        conn.commit()
        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        conn.close()


def get_user_by_email(email):
    conn = get_db_connection()

    user = conn.execute(
        "SELECT * FROM users WHERE email = ?",
        (email,)
    ).fetchone()

    conn.close()

    return user
def save_resume(user_id, filename, candidate_name, email, phone,
                skills, scores):

    conn = get_db_connection()

    conn.execute("""
        INSERT INTO resumes (
            user_id, filename, candidate_name, email, phone,
            skills, impact_score, brevity_score,
            style_score, soft_skills_score
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        user_id,
        filename,
        candidate_name,
        email,
        phone,
        skills,
        scores["impact"],
        scores["brevity"],
        scores["style"],
        scores["soft_skills"]
    ))

    conn.commit()
    conn.close()    
def get_user_resumes(user_id, search="", sort="newest"):

    conn = get_db_connection()

    # Validate sorting order
    sort_order = "ASC" if sort == "oldest" else "DESC"

    if search:
        resumes = conn.execute(
            f"""
            SELECT * FROM resumes
            WHERE user_id = ?
            AND (
                candidate_name LIKE ?
                OR email LIKE ?
                OR skills LIKE ?
            )
            ORDER BY created_at {sort_order}
            """,
            (
                user_id,
                "%" + search + "%",
                "%" + search + "%",
                "%" + search + "%"
            )
        ).fetchall()

    else:
        resumes = conn.execute(
            f"""
            SELECT * FROM resumes
            WHERE user_id = ?
            ORDER BY created_at {sort_order}
            """,
            (user_id,)
        ).fetchall()

    conn.close()

    return resumes 
def get_resume_by_id(resume_id, user_id):

    conn = get_db_connection()

    resume = conn.execute(
        """
        SELECT * FROM resumes
        WHERE id = ? AND user_id = ?
        """,
        (resume_id, user_id)
    ).fetchone()

    conn.close()

    return resume    
def delete_resume(resume_id, user_id):

    conn = get_db_connection()

    conn.execute(
        """
        DELETE FROM resumes
        WHERE id = ? AND user_id = ?
        """,
        (resume_id, user_id)
    )

    conn.commit()
    conn.close()    
def get_all_users():
    conn = get_db_connection()

    users = conn.execute("""
        SELECT id, name, email, role, created_at
        FROM users
        ORDER BY created_at DESC
    """).fetchall()

    conn.close()

    return users
def get_all_resumes():
    conn = get_db_connection()

    resumes = conn.execute("""
        SELECT id, candidate_name, email, filename, created_at
        FROM resumes
        ORDER BY created_at DESC
    """).fetchall()

    conn.close()

    return resumes
def get_user_by_id(user_id):

    conn = get_db_connection()

    user = conn.execute(
        """
        SELECT id, name, email, role
        FROM users
        WHERE id = ?
        """,
        (user_id,)
    ).fetchone()

    conn.close()

    return user


def is_admin(user_id):

    user = get_user_by_id(user_id)

    return user is not None and user["role"] == "admin"    