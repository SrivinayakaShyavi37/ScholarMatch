from datetime import date, datetime
import pandas as pd


def check(row: pd.Series, profile: dict) -> tuple[bool, int, list[str], int]:
    reasons = []
    score = 0

    allowed_cats = [c.strip() for c in str(row["categories"]).split("|") if c.strip()]
    cat_ok = profile["category"] in allowed_cats or "All" in allowed_cats
    if cat_ok:
        score += 30
        reasons.append(f"Category '{profile['category']}' eligible")
    else:
        reasons.append(f"Requires category: {', '.join(allowed_cats)}")

    max_inc = int(row["max_income"])
    inc_ok = profile["income"] <= max_inc
    if inc_ok:
        score += 30
        reasons.append(f"Income ₹{profile['income']:,} <= ₹{max_inc:,}")
    else:
        reasons.append(f"Income exceeds limit of ₹{max_inc:,}")

    req_state = str(row["state"]).strip()
    state_ok = req_state == "All" or req_state.lower() == profile["state"].lower()
    if state_ok:
        score += 15
        reasons.append(f"State match ({req_state})")
    else:
        reasons.append(f"Restricted to {req_state}")

    req_gender = str(row["gender"]).strip()
    gender_ok = req_gender == "All" or req_gender.lower() == profile["gender"].lower()
    if gender_ok:
        score += 10
        reasons.append("Gender requirement met")
    else:
        reasons.append(f"Only for {req_gender} applicants")

    allowed_levels = [lv.strip() for lv in str(row["course_level"]).split("|") if lv.strip()]
    level_ok = profile["level"] in allowed_levels or "All" in allowed_levels
    if level_ok:
        score += 15
        reasons.append(f"Course level ({profile['level']}) eligible")
    else:
        reasons.append(f"Only for {', '.join(allowed_levels)}")

    try:
        dl_date = datetime.strptime(str(row["deadline"]).strip(), "%Y-%m-%d").date()
        days_left = (dl_date - date.today()).days
    except ValueError:
        days_left = 30

    is_eligible = cat_ok and inc_ok and state_ok and gender_ok and level_ok and days_left >= 0
    return is_eligible, score, reasons, days_left


def evaluate(df: pd.DataFrame, profile: dict) -> list[dict]:
    if df.empty:
        return []

    records = []
    for _, row in df.iterrows():
        eligible, score, reasons, days_left = check(row, profile)
        item = {
            "name": str(row["name"]),
            "provider": str(row["provider"]),
            "amount": int(row["amount"]),
            "deadline": str(row["deadline"]),
            "categories": str(row["categories"]),
            "max_income": int(row["max_income"]),
            "state": str(row["state"]),
            "gender": str(row["gender"]),
            "course_level": str(row["course_level"]),
            "apply_link": str(row["apply_link"]),
            "eligible": bool(eligible),
            "match_score": int(score),
            "days_left": int(days_left),
            "status": (
                "Expired" if days_left < 0
                else ("Eligible" if eligible else "Not Eligible")
            ),
            "reasons": reasons,
        }
        records.append(item)

    records.sort(
        key=lambda x: (
            x["eligible"],
            x["match_score"],
            x["amount"],
            -x["days_left"],
        ),
        reverse=True,
    )
    return records
