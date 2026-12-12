# AMS College of Engineering — Official Landing Page (Flask)

Official admission landing page for **Aalim Muhammed Salegh College of Engineering (AMSCE), Chennai** —
hero, departments, placements, admission roadmap (TNEA code 1101), eligibility, fees, campus life,
testimonials, FAQ, admission enquiry form, and a floating **AI chatbot** (Gemini-powered).

## Folder structure

```
ams-project/
├── app.py               ← Flask backend: pages, /api/chat, /api/admission
├── requirements.txt
├── .env.example         ← copy to .env and paste your Gemini API key
├── templates/
│   └── index.html       ← the landing page
└── static/
    ├── css/style.css    ← modern UI + scroll animations
    └── js/main.js       ← counters, filters, FAQ, slider, form
    └── js/chatbot.js    ← chatbot widget logic
```

## Run it (Windows)

```powershell
cd C:\Users\afzyt\Desktop\ams-project
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env     # then paste your GEMINI_API_KEY in .env
python app.py
```

Open **http://127.0.0.1:5000**

## Chatbot (Gemini)

- Get a free key at https://aistudio.google.com/apikey and put it in `.env` as `GEMINI_API_KEY=...`
- The chatbot answers from the college knowledge base in `app.py` (`COLLEGE_INFO`, `DEPARTMENTS`, `KNOWLEDGE`).
- **No key / Gemini down?** It automatically falls back to built-in answers — the site always works.
- Optional model override: `GEMINI_MODEL=gemini-2.0-flash` in `.env`.
- Check status anytime: `GET /api/health` → `{"gemini_enabled": true}`.

## Admission enquiries

Form submissions go to `POST /api/admission`, are validated, saved to **`enquiries.json`** (created in this folder at runtime), and return a reference like `AMS2026-3F9A2C`.

## Editing college data

Everything lives in **one place at the top of `app.py`**: `COLLEGE_INFO` (phone, email, code, location),
`DEPARTMENTS` (name/seats/careers), `RECRUITERS`, `FAQS`. The page *and* the chatbot update automatically.

> Fees, seat counts and placement figures shown on the page are indicative and labelled as such —
> confirm current values with the college before publishing.
