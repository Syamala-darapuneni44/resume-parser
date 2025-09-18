import re
import docx2txt
from PyPDF2 import PdfReader
import spacy

nlp = spacy.load("en_core_web_sm")  # SpaCy model

def extract_text(filepath):
    text = ""
    if filepath.endswith(".pdf"):
        reader = PdfReader(filepath)
        for page in reader.pages:
            if page.extract_text():
                text += page.extract_text() + "\n"
    elif filepath.endswith(".docx"):
        text = docx2txt.process(filepath)
    else:
        with open(filepath, "r", errors="ignore") as f:
            text = f.read()
    return text


def extract_name(text):
    ignore_words = ["summary", "detail", "objective", "seeking", "address", "location", "andhra"]
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    
    # Remove lines with emails or phones
    lines = [l for l in lines if not re.search(r"[\w\.-]+@[\w\.-]+|\+?\d[\d \-]{8,15}\d", l)]
    
    for line in lines[:10]:
        lw = line.lower()
        if not any(word in lw for word in ignore_words):
            words = line.split()
            if 2 <= len(words) <= 5 and all(w.isalpha() or "-" in w or "'" in w for w in words):
                return line.strip()
    
    # Fallback to SpaCy NER
    doc = nlp(text)
    for ent in doc.ents:
        if ent.label_ == "PERSON":
            candidate_name = ent.text.strip()
            if not any(word in candidate_name.lower() for word in ignore_words):
                return candidate_name
    
    return "Not Found"


def extract_email(text):
    match = re.search(r"[\w\.-]+@[\w\.-]+", text)
    return match.group() if match else "Not Found"


def extract_phone(text):
    match = re.search(r"\+?\d[\d \-]{8,15}\d", text)
    return match.group() if match else "Not Found"


def extract_sections(text):
    """
    Extract sections strictly by headers.
    Each section is independent (Education, Projects, Skills, etc.)
    """
    sections = {}
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    current = None

    for line in lines:
        uline = line.upper()
        # Section headers are usually short and all caps
        if re.match(r"^[A-Z &/-]+$", uline) and len(uline.split()) <= 5:
            current = uline
            sections[current] = []
        elif current:
            sections[current].append(line)

    return sections


def clean_list(items):
    return [line.strip("•:- ").strip() for line in items if line.strip()]


def parse_projects(project_lines):
    lines = clean_list(project_lines)
    projects = []
    temp = ""
    for line in lines:
        if re.search(r"\b\d{4}\b", line) and temp:
            projects.append(temp.strip())
            temp = line
        else:
            temp += " " + line
    if temp:
        projects.append(temp.strip())
    return projects


def parse_skills(skill_lines):
    lines = clean_list(skill_lines)
    skills = []
    for line in lines:
        if ":" in line:
            category, items = line.split(":", 1)
            items = [i.strip("().") for i in re.split(r",|;", items) if i.strip()]
            skills.extend([f"{category.strip()} - {i}" for i in items])
        else:
            items = [i.strip("().") for i in re.split(r",|;", line) if i.strip()]
            skills.extend(items)
    return skills


def parse_resume(filepath):
    text = extract_text(filepath)
    if not text:
        return {}

    data = {
        "Name": extract_name(text),
        "Email": extract_email(text),
        "Phone": extract_phone(text),
        "Education": [],
        "Projects": [],
        "Skills": [],
        "Achievements": [],
        "Certifications": [],
        "Experience": []
    }

    sections = extract_sections(text)

    # Education
    if "EDUCATION" in sections:
        data["Education"] = clean_list(sections["EDUCATION"])

    # Projects
    if "PROJECTS" in sections:
        data["Projects"] = parse_projects(sections["PROJECTS"])

    # Skills
    for key in ["SKILLS", "TECHNICAL SKILLS"]:
        if key in sections:
            data["Skills"].extend(parse_skills(sections[key]))
    data["Skills"] = list(dict.fromkeys(data["Skills"]))  # remove duplicates

    # Achievements & Certifications
    for key in ["ACHIEVEMENTS", "CERTIFICATIONS", "LEADERSHIP & CERTIFICATIONS"]:
        if key in sections:
            items = clean_list(sections[key])
            if "CERTIFICATION" in key:
                data["Certifications"].extend(items)
            else:
                data["Achievements"].extend(items)

    # Experience
    for key in ["EXPERIENCE", "WORK EXPERIENCE", "PROFESSIONAL EXPERIENCE"]:
        if key in sections:
            data["Experience"].extend(clean_list(sections[key]))

    return data
