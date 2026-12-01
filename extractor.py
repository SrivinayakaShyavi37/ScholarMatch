import re
from datetime import datetime
from pypdf import PdfReader

STATES = [
    "Andhra Pradesh", "Assam", "Bihar", "Delhi", "Gujarat", "Karnataka", "Kerala",
    "Madhya Pradesh", "Maharashtra", "Odisha", "Punjab", "Rajasthan", "Tamil Nadu",
    "Telangana", "Uttar Pradesh", "West Bengal"
]


def clean(text: str) -> str:
    if not text:
        return ""
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{2,}", "\n", text)
    return text.strip()


def pdf_to_text(file_stream) -> str:
    reader = PdfReader(file_stream)
    pages = []
    for page in reader.pages:
        pages.append(page.extract_text() or "")
    return clean("\n".join(pages))


def _parse_rupees(text: str, keywords: list[str], default: int) -> int:
    for kw in keywords:
        pattern = rf"{kw}[^0-9]{{0,35}}(?:rs\.?|inr|₹)?\s*([\d,]+(?:\.\d+)?)\s*(lakh|lakhs|lac|k)?"
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            raw_num = float(match.group(1).replace(",", ""))
            unit = (match.group(2) or "").lower()
            if unit in ("lakh", "lakhs", "lac"):
                return int(raw_num * 100000)
            if unit == "k":
                return int(raw_num * 1000)
            return int(raw_num)
    return default


def _parse_deadline(text: str) -> str:
    iso = re.search(r"\b(202[6-9]-\d{2}-\d{2})\b", text)
    if iso:
        return iso.group(1)

    dmy_word = re.search(
        r"\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December)\s+(202[6-9])\b",
        text,
        flags=re.IGNORECASE,
    )
    if dmy_word:
        dt = datetime.strptime(
            f"{dmy_word.group(1)} {dmy_word.group(2).title()} {dmy_word.group(3)}",
            "%d %B %Y",
        )
        return dt.strftime("%Y-%m-%d")

    dmy_num = re.search(r"\b(\d{1,2})[/-](\d{1,2})[/-](202[6-9])\b", text)
    if dmy_num:
        day, month, year = map(int, dmy_num.groups())
        try:
            return datetime(year, month, day).strftime("%Y-%m-%d")
        except ValueError:
            pass

    return "2026-12-31"


def extract_details(raw_text: str) -> dict:
    text = clean(raw_text)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    title = "Extracted Scholarship Scheme"
    for ln in lines[:5]:
        if "scholarship" in ln.lower() or "fellowship" in ln.lower() or len(ln) <= 80:
            title = ln[:90]
            break

    found_cats = []
    for cat in ["General", "OBC", "SC", "ST", "EWS"]:
        if re.search(rf"\b{cat}\b", text, flags=re.IGNORECASE):
            found_cats.append(cat)
    if not found_cats:
        found_cats = ["General", "OBC", "SC", "ST", "EWS"]

    detected_state = "All"
    for st_name in STATES:
        if re.search(rf"\b{re.escape(st_name)}\b", text, flags=re.IGNORECASE):
            detected_state = st_name
            break

    gender = "Female" if re.search(r"\b(female|girls|women|girl child)\b", text, flags=re.IGNORECASE) else "All"

    levels = []
    if re.search(r"\b(ug|undergraduate|b\.tech|b\.e|bsc|bcom|ba)\b", text, flags=re.IGNORECASE):
        levels.append("UG")
    if re.search(r"\b(pg|postgraduate|m\.tech|msc|mba|mca)\b", text, flags=re.IGNORECASE):
        levels.append("PG")
    if re.search(r"\b(diploma|polytechnic)\b", text, flags=re.IGNORECASE):
        levels.append("Diploma")
    if not levels:
        levels = ["UG", "PG", "Diploma"]

    amount = _parse_rupees(text, ["scholarship amount", "award", "grant", "stipend", "assistance"], 50000)
    max_income = _parse_rupees(text, ["income", "annual family income", "ceiling", "not exceed"], 600000)
    deadline = _parse_deadline(text)

    return {
        "name": title,
        "provider": "Extracted from Notice/PDF",
        "amount": amount,
        "deadline": deadline,
        "categories": "|".join(found_cats),
        "max_income": max_income,
        "state": detected_state,
        "gender": gender,
        "course_level": "|".join(levels),
        "apply_link": "https://scholarships.gov.in",
    }
