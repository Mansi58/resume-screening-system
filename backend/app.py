from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import os
import pdfplumber
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.platypus import Table, TableStyle

from database import get_connection, save_candidate, get_ranking

app = Flask(__name__)
CORS(app)

# ==========================================
# UPLOAD FOLDER SETUP
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


# ==========================================
# HOME ROUTE
# ==========================================

@app.route("/")
def home():
    return "Resume Screening Backend Running Successfully!"


# ==========================================
# TEXT EXTRACTION
# ==========================================

def extract_text(file_path):
    text = ""
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            content = page.extract_text()
            if content:
                text += content
    return text


# ==========================================
# SIMILARITY CALCULATION
# ==========================================

def calculate_similarity(resume_text, job_description):
    documents = [resume_text, job_description]
    tfidf = TfidfVectorizer()
    tfidf_matrix = tfidf.fit_transform(documents)
    score = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])
    return float(score[0][0]) * 100


# ==========================================
# MULTIPLE RESUME UPLOAD
# ==========================================

@app.route("/upload", methods=["POST"])
def upload_multiple():
    try:
        files = request.files.getlist("resume")
        job_description = request.form.get("job_description", "")

        if not files:
            return jsonify({"error": "No files uploaded"}), 400

        results = []

        for file in files:
            if file.filename == "":
                continue

            file_path = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
            file.save(file_path)

            resume_text = extract_text(file_path)
            score = calculate_similarity(resume_text, job_description)

            status = "Shortlisted" if score > 60 else "Rejected"

            save_candidate(file.filename, file_path, score, status)

            results.append({
                "name": file.filename,
                "score": score,
                "status": status
            })

        return jsonify(results)

    except Exception as e:
        print("Upload Error:", e)
        return jsonify({"error": str(e)}), 500


# ==========================================
# RANKING ROUTE
# ==========================================

@app.route("/ranking", methods=["GET"])
def ranking():
    try:
        data = get_ranking()
        return jsonify(data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ==========================================
# ADMIN LOGIN
# ==========================================

@app.route("/login", methods=["POST"])
def login():
    try:
        data = request.json
        username = data.get("username", "").strip()
        password = data.get("password", "").strip()

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM admins WHERE username=%s AND password=%s",
            (username, password)
        )

        admin = cursor.fetchone()
        conn.close()

        if admin:
            return jsonify({"message": "Login successful"})
        else:
            return jsonify({"error": "Invalid credentials"}), 401

    except Exception as e:
        print("Login Error:", e)
        return jsonify({"error": str(e)}), 500


# ==========================================
# PDF REPORT GENERATION
# ==========================================

@app.route("/generate-report")
def generate_report():
    try:
        data = get_ranking()

        file_path = os.path.join(BASE_DIR, "ranking_report.pdf")
        doc = SimpleDocTemplate(file_path)
        elements = []

        styles = getSampleStyleSheet()

        elements.append(Paragraph("Resume Screening Report", styles["Title"]))
        elements.append(Spacer(1, 20))

        table_data = [["Name", "Score (%)", "Status"]]

        for row in data:
            table_data.append([
                row["name"],
                f"{round(row['score'], 2)}",
                row["status"]
            ])

        table = Table(table_data)

        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ]))

        elements.append(table)
        doc.build(elements)

        return send_file(file_path, as_attachment=True)

    except Exception as e:
        print("PDF Error:", e)
        return jsonify({"error": str(e)}), 500


# ==========================================
# RUN APP
# ==========================================

if __name__ == "__main__":
    app.run(debug=True)