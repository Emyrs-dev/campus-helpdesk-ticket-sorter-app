"""
Campus Helpdesk Ticket Sorter - the sorting engine.

All data work and machine learning steps use only NumPy and Pandas:
    clean text -> count keywords (features) -> choose category -> score priority -> sort

Run this file on its own for a quick demo in the terminal:
    python ticket_sorter.py
"""
import os

import numpy as np
import pandas as pd

# Folder of this file, so the data is found from anywhere
HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, "data")
DATASET_FILE = "campus_tickets.csv"     # the sample dataset (with correct labels)
NEW_TICKETS_FILE = "new_tickets.csv"    # complaints typed into the app
RESOLVED_FILE = "resolved_tickets.csv"  # tickets marked as resolved

COLUMNS = ["ticket_id", "date_submitted", "student_id", "location", "complaint",
           "true_category"]

# ---------------------------------------------------------------- rules (the "model")
CATEGORY_KEYWORDS = {
    "Network Issue": ["wifi", "wi fi", "internet", "network", "router", "connection",
                      "disconnecting", "disconnects", "access points", "hotspot", "ethernet"],

    "Hostel Maintenance": ["tap", "leaking", "leak", "toilet", "blocked", "pipe", "burst",
                           "plumbing", "water", "flooding", "door", "lock", "window", "bed",
                           "mattress", "roof", "wardrobe", "bathroom", "shower", "sink"],

    "Electricity": ["power", "no power", "electricity", "electric", "light", "bulb", "socket",
                    "switch", "shock", "sparking", "smoke", "fan", "outage", "generator",
                    "voltage", "wiring", "blackout"],

    "Course Registration": ["register", "registration", "course", "courses", "add drop",
                            "credit", "credits", "units", "slip", "form", "enrol", "enroll",
                            "fees"],

    "Student Portal": ["portal", "login", "log in", "logging", "password", "website", "page",
                       "account", "results", "error", "loading", "exam card"],
}
CATEGORY_NAMES = list(CATEGORY_KEYWORDS.keys())

URGENT_WORDS = ["urgent", "urgently", "emergency", "danger", "dangerous", "fire", "smoke",
                "burning", "sparking", "shock", "flooding", "flood", "burst", "exam", "exams",
                "test", "deadline", "whole hostel", "cannot lock", "stolen"]

MINOR_WORDS = ["request", "suggestion", "please add", "slow", "sometimes", "minor",
               "when possible"]

BASE_POINTS = {"Electricity": 2, "Course Registration": 2, "Network Issue": 1,
               "Hostel Maintenance": 1, "Student Portal": 1, "Other": 0}

DEPARTMENTS = {
    "Network Issue": "ICT Unit (Network)",
    "Hostel Maintenance": "Works & Maintenance",
    "Electricity": "Electrical Services",
    "Course Registration": "Academic Registry",
    "Student Portal": "ICT Unit (Portal Support)",
    "Other": "Student Affairs Desk",
}

RESPONSE_TIMES = {"High": "Within 4 hours", "Medium": "Within 24 hours",
                  "Low": "Within 3 days"}
PRIORITY_RANK = {"High": 1, "Medium": 2, "Low": 3}


# ---------------------------------------------------------------- step 1: cleaning
def clean_text(text):
    # Missing -> empty text
    if pd.isnull(text):
        return ""

    # Lowercase
    text = str(text).lower()

    # Replace punctuation with spaces
    cleaned = ""
    for character in text:
        if character.isalnum() or character == " ":
            cleaned = cleaned + character
        else:
            cleaned = cleaned + " "

    # Remove extra spaces
    words = cleaned.split()
    return " ".join(words)


def clean_tickets(raw):
    """Fill missing values, clean the text, drop empty and duplicate tickets."""
    tickets = raw.copy()
    tickets["location"] = tickets["location"].fillna("Unknown")
    tickets["complaint"] = tickets["complaint"].fillna("").str.strip()
    tickets["clean_text"] = tickets["complaint"].apply(clean_text)

    tickets = tickets[tickets["clean_text"] != ""].copy()                  # empty
    tickets = tickets.drop_duplicates(subset=["student_id", "clean_text"]).copy()

    tickets["date_submitted"] = pd.to_datetime(tickets["date_submitted"])
    return tickets.reset_index(drop=True)


# ---------------------------------------------------------------- step 2: features
def find_keywords(text, keyword_list):
    # Whole words only: "fan" must not match "fantastic"
    padded_text = " " + text + " "
    found = []
    for word in keyword_list:
        if " " + word + " " in padded_text:
            found.append(word)
    return found


def count_keywords(text, keyword_list):
    return len(find_keywords(text, keyword_list))


def build_features(texts):
    """Feature matrix X: one row per ticket, one keyword count per category."""
    rows = []
    for text in texts:
        row = []
        for category in CATEGORY_NAMES:
            row.append(count_keywords(text, CATEGORY_KEYWORDS[category]))
        rows.append(row)
    return np.array(rows, dtype=int).reshape(len(rows), len(CATEGORY_NAMES))


# ---------------------------------------------------------------- step 3: classification
def classify(X):
    """Highest keyword count wins; no keywords means "Other"."""
    total = X.sum(axis=1)
    best = np.array(CATEGORY_NAMES)[np.argmax(X, axis=1)] if len(X) else np.array([])
    categories = np.where(total == 0, "Other", best)
    confidence = np.round(X.max(axis=1, initial=0) / np.maximum(total, 1) * 100)
    return categories, confidence


# ---------------------------------------------------------------- step 4: priority
def score_priority(texts, categories):
    """Score = base points + 2 per urgent word - 1 per minor word."""
    urgent = np.array([count_keywords(t, URGENT_WORDS) for t in texts], dtype=int)
    minor = np.array([count_keywords(t, MINOR_WORDS) for t in texts], dtype=int)
    base = pd.Series(categories, dtype=object).map(BASE_POINTS).to_numpy(dtype=int)

    scores = base + 2 * urgent - 1 * minor
    # 3+ = High, 1-2 = Medium, else Low
    priorities = np.select([scores >= 3, scores >= 1], ["High", "Medium"], default="Low")
    return scores, priorities


# ---------------------------------------------------------------- full pipeline
def process(tickets):
    """Run every step on a cleaned table. Returns the results and the feature matrix X."""
    result = tickets.copy()
    X = build_features(result["clean_text"])

    categories, confidence = classify(X)
    result["category"] = categories
    result["confidence"] = confidence
    result["department"] = result["category"].map(DEPARTMENTS)

    scores, priorities = score_priority(result["clean_text"], categories)
    result["priority_score"] = scores
    result["priority"] = priorities
    result["response_time"] = result["priority"].map(RESPONSE_TIMES)
    return result, X


def sort_queue(processed):
    """High first, then oldest first. Position 1 is handled first."""
    queue = processed.copy()
    queue["priority_rank"] = queue["priority"].map(PRIORITY_RANK)
    queue = queue.sort_values(by=["priority_rank", "date_submitted", "ticket_id"])
    queue = queue.reset_index(drop=True)
    queue.index = queue.index + 1
    return queue


def evaluate(processed):
    """Compare predictions with the correct labels (only tickets that have a label)."""
    labelled = processed[processed["true_category"].notna()]
    correct = (labelled["category"] == labelled["true_category"]).to_numpy()
    accuracy = float(np.mean(correct) * 100) if len(correct) else 0.0
    confusion = pd.crosstab(labelled["true_category"], labelled["category"],
                            rownames=["Actual"], colnames=["Predicted"])
    mistakes = labelled[labelled["category"] != labelled["true_category"]]
    return {"accuracy": accuracy, "correct": int(correct.sum()), "total": len(correct),
            "confusion": confusion, "mistakes": mistakes}


def sort_ticket(complaint):
    """Sort one new complaint and explain why. Returns None for an empty complaint."""
    text = clean_text(complaint)
    if text == "":
        return None

    X = build_features([text])
    categories, confidence = classify(X)
    category = str(categories[0])
    scores, priorities = score_priority([text], categories)
    priority = str(priorities[0])

    keywords = find_keywords(text, CATEGORY_KEYWORDS[category]) if category != "Other" else []
    return {
        "clean_text": text,
        "features": dict(zip(CATEGORY_NAMES, [int(v) for v in X[0]])),
        "category": category,
        "confidence": int(confidence[0]),
        "department": DEPARTMENTS[category],
        "keywords": keywords,
        "urgent_words": find_keywords(text, URGENT_WORDS),
        "minor_words": find_keywords(text, MINOR_WORDS),
        "base_points": BASE_POINTS[category],
        "score": int(scores[0]),
        "priority": priority,
        "response_time": RESPONSE_TIMES[priority],
    }


# ---------------------------------------------------------------- saving and loading
def read_csv(path):
    if not os.path.exists(path):
        return pd.DataFrame(columns=COLUMNS)
    return pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[""])


def load_dataset(data_dir=DATA_DIR):
    """The sample dataset plus any complaints typed into the app."""
    dataset = read_csv(os.path.join(data_dir, DATASET_FILE))
    new = read_csv(os.path.join(data_dir, NEW_TICKETS_FILE))
    if len(new) == 0:
        return dataset
    return pd.concat([dataset, new], ignore_index=True)


def load_resolved(data_dir=DATA_DIR):
    resolved = read_csv(os.path.join(data_dir, RESOLVED_FILE))
    if "ticket_id" not in resolved.columns:
        return set()
    return set(resolved["ticket_id"].dropna())


def next_ticket_id(raw):
    numbers = raw["ticket_id"].str.extract(r"(\d+)")[0].dropna().astype(int)
    next_number = int(numbers.max()) + 1 if len(numbers) else 1
    return "T" + str(next_number).zfill(3)


def save_new_ticket(ticket, data_dir=DATA_DIR):
    path = os.path.join(data_dir, NEW_TICKETS_FILE)
    row = pd.DataFrame([ticket], columns=COLUMNS)
    row.to_csv(path, mode="a", header=not os.path.exists(path), index=False)


def save_resolved(ticket_id, data_dir=DATA_DIR):
    path = os.path.join(data_dir, RESOLVED_FILE)
    row = pd.DataFrame([{"ticket_id": ticket_id,
                         "resolved_on": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M")}])
    row.to_csv(path, mode="a", header=not os.path.exists(path), index=False)


def reset_demo(data_dir=DATA_DIR):
    """Remove typed-in and resolved tickets, back to the original 33."""
    for name in (NEW_TICKETS_FILE, RESOLVED_FILE):
        path = os.path.join(data_dir, name)
        if os.path.exists(path):
            os.remove(path)


# ---------------------------------------------------------------- terminal demo
if __name__ == "__main__":
    pd.set_option("display.width", 200)
    pd.set_option("display.max_colwidth", 60)

    raw = load_dataset()
    tickets = clean_tickets(raw)
    processed, X = process(tickets)
    queue = sort_queue(processed)
    results = evaluate(processed)

    print("CAMPUS HELPDESK TICKET SORTER")
    print("Raw tickets:", len(raw), "| After cleaning:", len(tickets))
    print("Feature matrix X:", X.shape)
    print()
    print(queue[["ticket_id", "complaint", "category", "priority"]].to_string())
    print()
    print("Accuracy: {:.1f}% ({} of {} correct)".format(
        results["accuracy"], results["correct"], results["total"]))
    print()
    example = "There is no electricity in the library and I have an exam tomorrow"
    answer = sort_ticket(example)
    print("New complaint:", example)
    print("->", answer["category"], "|", answer["department"], "|", answer["priority"])
