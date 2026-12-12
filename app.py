"""
AMS College of Engineering - Official Landing Page (Flask)
------------------------------------------------------------
Run:
    pip install -r requirements.txt
    copy .env.example .env   -> paste your GEMINI_API_KEY
    python app.py            -> http://127.0.0.1:5000

Chatbot: POST /api/chat  {"message": "...", "history": [...]}
  -> Uses Google Gemini when GEMINI_API_KEY is set.
  -> Falls back to the built-in college knowledge base when no key
     is set / Gemini is unreachable, so the site always works.
Admission: POST /api/admission  -> saved to enquiries.json + reference id
Edit college data in one place: DEPARTMENTS / COLLEGE_INFO below.
"""
import json
import os
import re
import secrets
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, jsonify, render_template, request

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass  # python-dotenv optional; env vars still work

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False

BASE_DIR = Path(__file__).resolve().parent
ENQUIRIES_FILE = BASE_DIR / "enquiries.json"

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash").strip()

# ----------------------------------------------------------------------------
# SINGLE SOURCE OF TRUTH - edit college data here (page + chatbot both use it)
# ----------------------------------------------------------------------------
COLLEGE_INFO = {
    "name": "Aalim Muhammed Salegh College of Engineering",
    "short_name": "AMS College of Engineering",
    "tagline": "Engineer Your Future. Lead Tomorrow.",
    "established": 2000,
    "affiliation": "Affiliated to Anna University, Chennai",
    "approval": "Approved by AICTE, New Delhi",
    "accreditation": "NBA-accredited UG programmes",
    "counselling_code": "1101",
    "location": "Nizara Educational Campus, Muthapudupet, Avadi IAF, Chennai - 600 055",
    "phone": "+91 98848 45678",
    "phone_2": "+91 82200 23360",
    "email": "info@aalimec.ac.in",
    "website": "https://aalimec.ac.in",
    "admission_year": "2026-27",
}

DEPARTMENTS = [
    {"code": "CSE", "name": "Computer Science & Engineering", "degree": "B.E.",
     "duration": "4 Years", "seats": 120, "category": "cs",
     "icon": "💻", "blurb": "Software, algorithms, systems and product engineering with strong coding labs from year one.",
     "careers": "Software Engineer, SDE, Developer, System Analyst"},
    {"code": "ECE", "name": "Electronics & Communication Engineering", "degree": "B.E.",
     "duration": "4 Years", "seats": 120, "category": "core",
     "icon": "📡", "blurb": "Circuits, embedded systems, VLSI, telecom and IoT - hardware meets intelligent systems.",
     "careers": "Embedded Engineer, VLSI Engineer, Telecom Engineer"},
    {"code": "EEE", "name": "Electrical & Electronics Engineering", "degree": "B.E.",
     "duration": "4 Years", "seats": 30, "category": "core",
     "icon": "⚡", "blurb": "Power systems, machines, control and smart grids for the energy transition.",
     "careers": "Power Engineer, Automation Engineer, Energy Analyst"},
    {"code": "MECH", "name": "Mechanical Engineering", "degree": "B.E.",
     "duration": "4 Years", "seats": 30, "category": "core",
     "icon": "⚙️", "blurb": "Design, manufacturing, thermal and automobile engineering with industry workshops.",
     "careers": "Design Engineer, Production Engineer, QA Engineer"},
    {"code": "CIVIL", "name": "Civil Engineering", "degree": "B.E.",
     "duration": "4 Years", "seats": 30, "category": "core",
     "icon": "🏗️", "blurb": "Structures, transportation, surveying and sustainable infrastructure for growing cities.",
     "careers": "Structural Engineer, Site Engineer, Project Engineer"},
    {"code": "IT", "name": "Information Technology", "degree": "B.Tech",
     "duration": "4 Years", "seats": 60, "category": "cs",
     "icon": "☁️", "blurb": "Networks, cloud, security and IT infrastructure for modern digital enterprises.",
     "careers": "Cloud Engineer, Network Engineer, DevOps Engineer"},
    {"code": "AIDS", "name": "Artificial Intelligence & Data Science", "degree": "B.Tech",
     "duration": "4 Years", "seats": 60, "category": "emerging",
     "icon": "🤖", "blurb": "Machine learning, data pipelines and analytics that turn data into decisions.",
     "careers": "Data Scientist, ML Engineer, Data Analyst"},
    {"code": "CYBER", "name": "CSE (Cyber Security)", "degree": "B.E.",
     "duration": "4 Years", "seats": 60, "category": "emerging",
     "icon": "🔐", "blurb": "Ethical hacking, SOC operations and security architecture for a safer digital world.",
     "careers": "Security Analyst, SOC Engineer, Ethical Hacker"},
    {"code": "AIML", "name": "CSE (AI & Machine Learning)", "degree": "B.Tech",
     "duration": "4 Years", "seats": 60, "category": "emerging",
     "icon": "🧠", "blurb": "Deep learning, NLP and computer vision with GPU-backed AI labs and projects.",
     "careers": "AI Engineer, ML Engineer, Research Engineer"},
    {"code": "CSBS", "name": "Computer Science & Business Systems", "degree": "B.Tech",
     "duration": "4 Years", "seats": 60, "category": "cs",
     "icon": "📈", "blurb": "Engineering plus business, product and data thinking - built with TCS iON curriculum.",
     "careers": "Business Analyst, Product Engineer, Consultant"},
]

RECRUITERS = ["TCS", "Infosys", "Wipro", "HCLTech", "Cognizant", "Zoho",
              "Capgemini", "Caterpillar", "Avalon", "Hinduja", "Flex", "Airtel"]

FAQS = [
    {"q": "How do I apply for admission to AMS?",
     "a": "Register for TNEA (Tamil Nadu Engineering Admissions) counselling, choose AMS College of Engineering with counselling code 1101 during choice filling, attend document verification, and confirm your seat after allotment. You can also fill the enquiry form on this page and our admission team will call you back."},
    {"q": "What is the eligibility for B.E. / B.Tech?",
     "a": "Pass in HSC (10+2) with Physics, Chemistry and Mathematics. Minimum average: OC 45%, BC/BCM 40%, MBC/DNC 40%, SC/SCA/ST 40% (as per TN govt norms). Vocational candidates with related subjects are also eligible as per norms."},
    {"q": "Which counselling code should I use for AMS?",
     "a": "Use counselling code 1101 for Aalim Muhammed Salegh College of Engineering in TNEA choice filling."},
    {"q": "What are the approximate fees?",
     "a": "Indicative tuition (TN Fee Fixation Committee): Government quota approx. Rs.50,000-55,000/year and Management quota approx. Rs.85,000-87,000/year, depending on the programme. Hostel, mess and transport are extra. Confirm the latest fee at admission."},
    {"q": "Does AMS provide hostel and transport?",
     "a": "Yes. The campus has separate boys' and girls' hostels, a central library, modern laboratories, sports and medical facilities, and bus transport across Chennai and Thiruvallur routes."},
    {"q": "What placement training does AMS offer?",
     "a": "Placement training runs from the first year: aptitude, coding, programming practice, communication skills, mock interviews and company-specific training, plus internships and industry visits."},
    {"q": "Is AMS affiliated and approved?",
     "a": "AMS is affiliated to Anna University, Chennai and approved by AICTE. Its core UG programmes (CSE, ECE, EEE, Mechanical) are NBA-accredited."},
]

KNOWLEDGE = f"""
College: {COLLEGE_INFO['name']} ({COLLEGE_INFO['short_name']}), established {COLLEGE_INFO['established']}.
{COLLEGE_INFO['affiliation']}; {COLLEGE_INFO['approval']}; {COLLEGE_INFO['accreditation']}.
Location: {COLLEGE_INFO['location']}. Counselling code for TNEA: {COLLEGE_INFO['counselling_code']}.
Admissions open for {COLLEGE_INFO['admission_year']}. Phone: {COLLEGE_INFO['phone']}, {COLLEGE_INFO['phone_2']}.
Email: {COLLEGE_INFO['email']}. Official website: {COLLEGE_INFO['website']}.

Departments (4-year UG): """ + "; ".join(
    f"{d['degree']} {d['name']} ({d['seats']} seats)" for d in DEPARTMENTS) + f""".

Eligibility: HSC 10+2 with Physics, Chemistry, Maths. Minimum average OC 45%, BC/BCM 40%,
MBC/DNC 40%, SC/SCA/ST 40%. Lateral entry (LE) into 2nd year for diploma holders as per norms.
Admission process: 1) Register on TNEA portal. 2) Choice-fill with code 1101.
3) Document verification. 4) Seat allotment. 5) Report to college and confirm admission.
Documents: 10th & 12th marksheets, transfer certificate, community certificate,
TNEA allotment order, passport photos, Aadhaar/PAN copies.

Fees (indicative, TN Fee Fixation): Govt quota approx Rs.50,000-55,000/year,
Management quota approx Rs.85,000-87,000/year by programme. Hostel/mess/transport extra.
Ask the admission office to confirm the current fee for a specific course.

Facilities: central library, modern labs, separate hostels for boys & girls, transport
across Chennai/Thiruvallur, sports complex, gym, medical centre, Wi-Fi campus,
anti-ragging committee, placement training from year 1 (aptitude, coding, communication,
mock interviews). Recruiters include TCS, Infosys, Wipro, HCLTech, Cognizant, Zoho,
Capgemini, Caterpillar and core manufacturing companies. Scholarships: govt community /
first-generation / merit scholarships as per TN norms - ask admission office for eligibility.
"""

SYSTEM_PROMPT = (
    "You are 'AMS Assistant', the friendly official chatbot of AMS College of Engineering "
    "(Aalim Muhammed Salegh College of Engineering, Chennai) on its landing page. "
    "Answer ONLY using the college details below; be concise (max ~120 words), warm and "
    "professional. If asked something not covered, politely say you don't have that detail "
    "and share the admission phone/email and suggest scrolling to the Admission Enquiry form. "
    "Never invent fees, dates, ranks or packages - say 'indicative / please confirm with "
    "the admission office' where relevant. Guide users to the Apply form on this page when "
    "they want to enquire.\n\nCOLLEGE DETAILS:\n" + KNOWLEDGE
)

# ----------------------------------------------------------------------------
# Fallback knowledge base (used when GEMINI_API_KEY is not set or fails)
# ----------------------------------------------------------------------------
FALLBACK_RULES = [
    (["fee", "fees", "cost", "tuition", "how much"],
     "Indicative tuition at AMS: Government quota is approx. Rs.50,000-55,000/year and "
     "Management quota approx. Rs.85,000-87,000/year depending on the course (TN Fee "
     "Fixation Committee norms). Hostel, mess and transport are extra. Please confirm the "
     "exact fee for your course with the admission office on " + COLLEGE_INFO["phone"] + "."),
    (["eligib", "criteria", "cutoff", "cut-off", "percentage", "marks", "12th", "hsc"],
     "For B.E./B.Tech you need HSC (10+2) with Physics, Chemistry and Maths. Minimum "
     "average: OC 45%, BC/BCM 40%, MBC/DNC 40%, SC/SCA/ST 40%. Admission is through TNEA "
     "counselling using college code 1101."),
    (["apply", "admission", "tnea", "counselling", "counseling", "join", "seat"],
     "Admissions for " + COLLEGE_INFO["admission_year"] + " are open! Steps: 1) Register for "
     "TNEA counselling online. 2) Choice-fill AMS College of Engineering - code 1101. "
     "3) Document verification. 4) Seat allotment. 5) Report to college to confirm. "
     "You can also fill the Admission Enquiry form on this page and we'll call you back."),
    (["course", "department", "branch", "stream", "cse", "ece", "eee", "mechanical",
      "civil", "it ", "ai", "data science", "cyber", "ml"],
     "AMS offers 10 UG programmes (4 years): B.E. CSE (120 seats), ECE (120), EEE (30), "
     "Mechanical (30), Civil (30), CSE Cyber Security (60); B.Tech IT (60), AI & Data "
     "Science (60), AI & ML (60), CS & Business Systems (60). See the Departments section "
     "on this page for details and careers for each branch."),
    (["placement", "job", "package", "salary", "recruit", "company", "companies"],
     "AMS runs placement training from the first year - aptitude, coding, communication "
     "skills and mock interviews. Recruiters include TCS, Infosys, Wipro, HCLTech, "
     "Cognizant, Zoho, Capgemini, Caterpillar and core engineering companies. Visit the "
     "Placements section on this page for more."),
    (["hostel", "transport", "bus", "stay", "accommodation"],
     "Yes - AMS has separate hostels for boys and girls on campus, plus bus transport "
     "across Chennai and Thiruvallur routes. The campus also has a library, labs, sports "
     "complex, gym and a medical centre."),
    (["location", "where", "address", "reach", "map", "chennai", "avadi"],
     "AMS is at: " + COLLEGE_INFO["location"] + ". It is well connected by road and rail "
     "from Chennai city (Avadi side). Tap the Contact section on this page for directions."),
    (["phone", "contact", "email", "call", "number"],
     "You can reach the admission office at " + COLLEGE_INFO["phone"] + " or " +
     COLLEGE_INFO["phone_2"] + ", or email " + COLLEGE_INFO["email"] + ". Or fill the "
     "Admission Enquiry form on this page."),
    (["document", "certificate", "required"],
     "Typically required: 10th & 12th marksheets, transfer certificate, community "
     "certificate, TNEA allotment order, passport-size photos and ID copies. Carry "
     "originals + photocopies for verification."),
    (["scholarship", "discount", "free"],
     "Government community, first-generation and merit scholarships apply as per Tamil "
     "Nadu norms. Please ask the admission office with your community/category to check "
     "which scholarship you qualify for."),
    (["hello", "hi", "hey", "namaste"],
     "Hello! Welcome to AMS College of Engineering. I can help with courses, eligibility, "
     "fees, admissions (TNEA code 1101), placements, hostel and transport. What would you "
     "like to know?"),
]


def fallback_reply(message: str) -> str:
    text = " " + message.lower() + " "
    for keywords, answer in FALLBACK_RULES:
        if any(k in text for k in keywords):
            return answer
    return ("I want to give you the right answer, but I don't have that detail. "
            "You can ask me about courses, fees, eligibility, TNEA admission (code 1101), "
            "placements, hostel or transport - or contact Admissions at " +
            COLLEGE_INFO["phone"] + " / " + COLLEGE_INFO["email"] +
            ". You can also fill the Admission Enquiry form on this page.")


def gemini_reply(message: str, history: list) -> str:
    """Call Gemini REST API with stdlib only (no extra SDK needed)."""
    contents = []
    for turn in history[-6:]:
        role = "model" if turn.get("role") == "assistant" else "user"
        txt = str(turn.get("text", "")).strip()
        if txt:
            contents.append({"role": role, "parts": [{"text": txt}]})
    contents.append({"role": "user", "parts": [{"text": message}]})

    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.4, "maxOutputTokens": 600},
    }
    url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
           f"{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}")
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["candidates"][0]["content"]["parts"][0]["text"].strip()


# ----------------------------------------------------------------------------
# Routes
# ----------------------------------------------------------------------------
@app.route("/")
def home():
    return render_template(
        "index.html",
        college=COLLEGE_INFO,
        departments=DEPARTMENTS,
        recruiters=RECRUITERS,
        faqs=FAQS,
    )


@app.route("/api/health")
def health():
    return jsonify(status="ok", gemini_enabled=bool(GEMINI_API_KEY),
                   model=GEMINI_MODEL if GEMINI_API_KEY else None)


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    if not message:
        return jsonify(error="Message is required."), 400
    if len(message) > 1000:
        message = message[:1000]
    history = data.get("history") if isinstance(data.get("history"), list) else []

    if GEMINI_API_KEY:
        try:
            return jsonify(reply=gemini_reply(message, history), source="gemini")
        except Exception as exc:  # quota / network / bad key -> graceful fallback
            app.logger.warning("Gemini failed (%s); using fallback.", type(exc).__name__)
    return jsonify(reply=fallback_reply(message), source="knowledge-base")


@app.route("/api/admission", methods=["POST"])
def admission():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    phone = re.sub(r"\D", "", str(data.get("phone", "")))
    email = str(data.get("email", "")).strip().lower()
    department = str(data.get("department", "")).strip()
    if len(name) < 2:
        return jsonify(error="Please enter your full name."), 400
    if not (10 <= len(phone) <= 13):
        return jsonify(error="Please enter a valid phone number."), 400
    if email and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        return jsonify(error="Please enter a valid email address."), 400
    valid_codes = {d["code"] for d in DEPARTMENTS} | {"HELP"}
    if department not in valid_codes:
        return jsonify(error="Please select a department."), 400

    record = {
        "reference": "AMS" + datetime.now().strftime("%Y") + "-" + secrets.token_hex(3).upper(),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "name": name,
        "phone": phone,
        "email": email,
        "district": str(data.get("district", "")).strip(),
        "department": department,
        "quota": str(data.get("quota", "")).strip(),
        "marks_12th": str(data.get("marks", "")).strip(),
        "message": str(data.get("message", "")).strip()[:500],
    }
    try:
        existing = json.loads(ENQUIRIES_FILE.read_text(encoding="utf-8")) \
            if ENQUIRIES_FILE.exists() else []
    except Exception:
        existing = []
    existing.append(record)
    ENQUIRIES_FILE.write_text(json.dumps(existing, indent=2), encoding="utf-8")

    return jsonify(ok=True, reference=record["reference"],
                   message=f"Thank you, {name.split()[0]}! Your enquiry ({record['reference']}) "
                           f"is received. Our admission team will call {phone} shortly."), 201


@app.errorhandler(404)
def not_found(e):
    if request.path.startswith("/api/"):
        return jsonify(error="Not found."), 404
    return render_template("index.html", college=COLLEGE_INFO, departments=DEPARTMENTS,
                           recruiters=RECRUITERS, faqs=FAQS), 404


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
