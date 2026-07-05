# 📄 Automated Resume Parser

A web application that extracts and categorizes information from resumes (PDF/TXT) using NLP.

## Features
- Upload PDF or TXT resumes via drag-and-drop
- Automatically extracts: Name, Email, Phone, Skills, Education, Years of Experience
- View and search all parsed resumes
- REST API endpoints for integration

## Technologies
- **Python** – Backend logic
- **Flask** – Web framework
- **spaCy** – NLP for named entity recognition
- **PDFPlumber** – PDF text extraction

## Setup & Run

### 1. Install dependencies
```bash
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

### 2. Run the app
```bash
python app.py
```

### 3. Open in browser
```
http://localhost:5000
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Upload page |
| POST | `/upload` | Upload and parse a resume |
| GET | `/resumes` | View all parsed resumes |
| GET | `/api/resumes` | Get all resumes as JSON |
| GET | `/search?q=python` | Search resumes by skill/name |

## Project Structure
```
resume-parser/
├── app.py              # Main Flask application
├── requirements.txt    # Python dependencies
├── templates/
│   ├── index.html      # Upload page
│   └── resumes.html    # Resume list page
└── uploads/            # Temporary upload storage
```

## Sample Output
```json
{
  "name": "Anju Sharma",
  "email": "anju@email.com",
  "phone": "+91 9876543210",
  "skills": ["Python", "Flask", "Machine Learning", "SQL"],
  "education": ["B.Tech Computer Science, Anna University, 2024"],
  "experience_years": 2
}
```
