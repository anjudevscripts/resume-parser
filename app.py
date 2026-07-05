from flask import Flask, request, render_template, jsonify
import pdfplumber
import spacy
import re
import os
import json
from datetime import datetime

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

# In-memory storage (replaces PostgreSQL for simplicity/portability)
resumes_db = []

# Load spaCy model
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    import subprocess
    subprocess.run(["python", "-m", "spacy", "download", "en_core_web_sm"])
    nlp = spacy.load("en_core_web_sm")

# ── Extraction helpers ────────────────────────────────────────────────────────

SKILL_KEYWORDS = [
    "python", "java", "javascript", "typescript", "c++", "c#", "ruby", "go", "rust", "php",
    "react", "angular", "vue", "node.js", "django", "flask", "fastapi", "spring", "express",
    "sql", "mysql", "postgresql", "mongodb", "redis", "sqlite",
    "aws", "azure", "gcp", "docker", "kubernetes", "terraform", "jenkins", "git", "github",
    "machine learning", "deep learning", "tensorflow", "keras", "pytorch", "scikit-learn",
    "nlp", "computer vision", "data analysis", "pandas", "numpy", "matplotlib",
    "html", "css", "rest api", "graphql", "microservices", "agile", "scrum",
]

EDUCATION_KEYWORDS = [
    "bachelor", "master", "phd", "doctorate", "b.e", "b.tech", "m.tech", "mba",
    "b.sc", "m.sc", "degree", "university", "college", "institute", "school",
    "engineering", "computer science", "information technology",
]

def extract_email(text):
    pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    matches = re.findall(pattern, text)
    return matches[0] if matches else None

def extract_phone(text):
    pattern = r'(\+?\d[\d\s\-().]{8,}\d)'
    matches = re.findall(pattern, text)
    return matches[0].strip() if matches else None

def extract_name(text, doc):
    lines = [l.strip() for l in text.split('\n') if l.strip()]
    for ent in doc.ents:
        if ent.label_ == "PERSON":
            return ent.text
    if lines:
        first = lines[0]
        if len(first.split()) <= 5 and not any(c in first for c in ['@', '/', '|']):
            return first
    return "Not found"

def extract_skills(text):
    text_lower = text.lower()
    found = [s.title() for s in SKILL_KEYWORDS if s in text_lower]
    return list(dict.fromkeys(found))  # deduplicate preserving order

def extract_education(text):
    lines = text.split('\n')
    edu_lines = []
    for line in lines:
        if any(kw in line.lower() for kw in EDUCATION_KEYWORDS):
            clean = line.strip()
            if clean and len(clean) > 5:
                edu_lines.append(clean)
    return edu_lines[:5]

def extract_experience_years(text):
    patterns = [
        r'(\d+)\+?\s*years?\s*of\s*experience',
        r'experience\s*of\s*(\d+)\+?\s*years?',
        r'(\d+)\+?\s*years?\s*experience',
    ]
    for p in patterns:
        m = re.search(p, text, re.IGNORECASE)
        if m:
            return int(m.group(1))
    return None

def parse_resume_text(text):
    doc = nlp(text[:100000])  # spaCy limit safety
    return {
        "name": extract_name(text, doc),
        "email": extract_email(text),
        "phone": extract_phone(text),
        "skills": extract_skills(text),
        "education": extract_education(text),
        "experience_years": extract_experience_years(text),
        "word_count": len(text.split()),
    }

def extract_text_from_pdf(filepath):
    text = ""
    with pdfplumber.open(filepath) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text

# ── Routes ────────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_resume():
    if 'resume' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['resume']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    allowed = {'pdf', 'txt'}
    ext = file.filename.rsplit('.', 1)[-1].lower()
    if ext not in allowed:
        return jsonify({'error': 'Only PDF and TXT files are supported'}), 400

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(filepath)

    try:
        if ext == 'pdf':
            text = extract_text_from_pdf(filepath)
        else:
            with open(filepath, 'r', errors='ignore') as f:
                text = f.read()

        if not text.strip():
            return jsonify({'error': 'Could not extract text from file'}), 400

        parsed = parse_resume_text(text)
        parsed['filename'] = file.filename
        parsed['uploaded_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        parsed['id'] = len(resumes_db) + 1

        resumes_db.append(parsed)

        return jsonify({'success': True, 'data': parsed})

    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        if os.path.exists(filepath):
            os.remove(filepath)

@app.route('/resumes')
def list_resumes():
    return render_template('resumes.html', resumes=resumes_db)

@app.route('/api/resumes')
def api_resumes():
    return jsonify(resumes_db)

@app.route('/search')
def search():
    query = request.args.get('q', '').lower()
    if not query:
        return jsonify(resumes_db)
    results = [
        r for r in resumes_db
        if query in r.get('name', '').lower()
        or query in r.get('email', '').lower()
        or any(query in s.lower() for s in r.get('skills', []))
    ]
    return jsonify(results)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
