import os
import pandas as pd
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename

from extractor import extract_text
from scoring import score_resume

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = "uploads"
REPORT_FILE = "resume_ranking_report.xlsx"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


@app.route("/", methods=["GET"])
def home():
    return jsonify({"message": "PlaceRank AI backend running"})


@app.route("/api/upload", methods=["POST"])
def upload_resumes():
    if "resumes" not in request.files:
        return jsonify({"error": "No files uploaded"}), 400

    files = request.files.getlist("resumes")
    results = []

    for file in files:
        filename = secure_filename(file.filename)
        ext = os.path.splitext(filename)[1].lower()

        if ext not in ALLOWED_EXTENSIONS:
            continue

        path = os.path.join(UPLOAD_FOLDER, filename)
        file.save(path)

        try:
            text = extract_text(path)
            result = score_resume(text, filename)
            results.append(result)
        except Exception as e:
            results.append({
                "name": "Error",
                "registerNumber": "Error",
                "fileName": filename,
                "score": 0,
                "strongAreas": [],
                "missingAreas": [str(e)],
                "suggestions": ["Check file format/content"]
            })

    results.sort(key=lambda x: x["score"], reverse=True)

    for index, item in enumerate(results, start=1):
        item["rank"] = index

    df = pd.DataFrame([
        {
            "Rank": r["rank"],
            "Name": r["name"],
            "Register Number": r["registerNumber"],
            "File Name": r["fileName"],
            "Score / 100": r["score"],
            "Strong Areas": ", ".join(r["strongAreas"]),
            "Missing Areas": ", ".join(r["missingAreas"]),
            "Suggestions": ", ".join(r["suggestions"])
        }
        for r in results
    ])

    df.to_excel(REPORT_FILE, index=False)

    return jsonify({
        "totalResumes": len(results),
        "top10": results[:10],
        "remaining": results[10:],
        "all": results
    })


@app.route("/api/download-report", methods=["GET"])
def download_report():
    if not os.path.exists(REPORT_FILE):
        return jsonify({"error": "Report not generated yet"}), 404

    return send_file(REPORT_FILE, as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True, port=5000)