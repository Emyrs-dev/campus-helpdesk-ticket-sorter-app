"""
Campus Helpdesk Ticket Sorter - web version for Vercel (Flask).

Vercel runs this file as a Python serverless function. The page itself is
public/index.html; it calls the JSON API below. All sorting is done by
ticket_sorter.py (NumPy + Pandas only).

The server keeps no data between requests (serverless). Complaints a visitor
types and the tickets they mark as resolved are kept in their browser and sent
with every request, so every visitor starts from the same 33 sample tickets.

Run locally:  python -m pip install numpy pandas flask
              python server.py        -> http://127.0.0.1:5000
"""
import os
import sys

import numpy as np
import pandas as pd
from flask import Flask, jsonify, request, send_from_directory

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

import ticket_sorter as ts  # noqa: E402

app = Flask(__name__)
app.json.sort_keys = False  # keep category order in the explanations

MAX_NEW_TICKETS = 200
MAX_TEXT = 1000

EXAMPLES = [
    "There is no electricity in the library and I have an exam tomorrow",
    "My hostel door lock is broken and I cannot lock it",
    "I cannot login to the student portal",
    "Water is leaking from the bathroom pipe",
    "The WiFi in my hostel room is very slow",
    "Registration portal won't let me add/drop courses before the deadline",
    "The canteen food is too salty",
]


# ---------------------------------------------------------------- helpers
_SAMPLE = None


def load_sample():
    global _SAMPLE
    if _SAMPLE is None:
        _SAMPLE = ts.read_csv(os.path.join(ts.DATA_DIR, ts.DATASET_FILE))
    return _SAMPLE


def text(value, limit=MAX_TEXT):
    if value is None:
        return ""
    return " ".join(str(value).split())[:limit]


def read_state(body):
    """The visitor's typed tickets and resolved ids, checked and trimmed."""
    new_tickets = []
    for item in (body.get("new_tickets") or [])[:MAX_NEW_TICKETS]:
        if not isinstance(item, dict):
            continue
        new_tickets.append({
            "ticket_id": text(item.get("ticket_id"), 20),
            "date_submitted": text(item.get("date_submitted"), 10),
            "student_id": text(item.get("student_id"), 40) or "Unknown",
            "location": text(item.get("location"), 60) or "Unknown",
            "complaint": text(item.get("complaint")),
            "true_category": np.nan,
        })
    resolved = {text(r, 20) for r in (body.get("resolved") or []) if r}
    return new_tickets, resolved


def current_raw(new_tickets):
    sample = load_sample()
    if not new_tickets:
        return sample
    valid = []
    for t in new_tickets:
        try:
            pd.Timestamp(t["date_submitted"])
        except (ValueError, TypeError):
            continue
        valid.append(t)
    if not valid:
        return sample
    return pd.concat([sample, pd.DataFrame(valid, columns=ts.COLUMNS)], ignore_index=True)


def records(frame):
    """DataFrame -> list of plain JSON-safe dicts."""
    out = []
    for row in frame.to_dict(orient="records"):
        clean = {}
        for k, v in row.items():
            if isinstance(v, pd.Timestamp):
                v = v.strftime("%Y-%m-%d")
            elif isinstance(v, np.integer):
                v = int(v)
            elif isinstance(v, (float, np.floating)):
                v = None if np.isnan(v) else float(v)
            elif v is not None and not isinstance(v, (str, bool)) and pd.isna(v):
                v = None
            clean[k] = v
        out.append(clean)
    return out


def matrix(frame):
    return {"index": [str(i) for i in frame.index],
            "columns": [str(c) for c in frame.columns],
            "data": [[int(v) for v in row] for row in frame.to_numpy()]}


def build_state(new_tickets, resolved):
    raw = current_raw(new_tickets)
    tickets = ts.clean_tickets(raw)
    processed, X = ts.process(tickets)
    open_tickets = processed[~processed["ticket_id"].isin(resolved)]
    queue = ts.sort_queue(open_tickets)
    results = ts.evaluate(processed)

    queue_out = queue.copy()
    queue_out.insert(0, "position", queue_out.index)
    queue_cols = ["position", "ticket_id", "date_submitted", "student_id", "location",
                  "complaint", "category", "department", "priority", "response_time"]

    confusion = results["confusion"]
    names = sorted(set(confusion.index) | set(confusion.columns))
    confusion = confusion.reindex(index=names, columns=names, fill_value=0)

    summary = pd.crosstab(queue["category"], queue["priority"], margins=True,
                          margins_name="Total") if len(queue) else pd.DataFrame()
    summary = summary.reindex(columns=["High", "Medium", "Low", "Total"], fill_value=0)

    mistakes = results["mistakes"][["ticket_id", "complaint", "true_category", "category"]]
    features = pd.DataFrame(X, columns=ts.CATEGORY_NAMES, index=processed["ticket_id"])

    return {
        "queue": records(queue_out[queue_cols]),
        "resolved_count": len(resolved & set(processed["ticket_id"])),
        "accuracy": results["accuracy"],
        "correct": results["correct"],
        "total": results["total"],
        "confusion": matrix(confusion),
        "summary": matrix(summary),
        "mistakes": records(mistakes),
        "features": matrix(features),
        "locations": sorted(set(raw["location"].dropna())),
        "departments": list(ts.DEPARTMENTS.values()),
        "categories": ts.CATEGORY_NAMES,
        "raw_count": len(raw),
        "clean_count": len(tickets),
        "versions": {"numpy": np.__version__, "pandas": pd.__version__},
    }


# ---------------------------------------------------------------- routes
@app.route("/")
def index():
    return send_from_directory(os.path.join(ROOT, "public"), "index.html")


@app.get("/api/examples")
def examples():
    return jsonify(EXAMPLES)


@app.post("/api/state")
def state():
    body = request.get_json(silent=True) or {}
    new_tickets, resolved = read_state(body)
    return jsonify(build_state(new_tickets, resolved))


@app.post("/api/explain")
def explain():
    body = request.get_json(silent=True) or {}
    answer = ts.sort_ticket(text(body.get("complaint")))
    if answer is None:
        return jsonify({"error": "Please type a complaint first."}), 400
    return jsonify(answer)


@app.post("/api/sort")
def sort():
    """Sort a new complaint. Returns the new ticket for the browser to keep."""
    body = request.get_json(silent=True) or {}
    new_tickets, resolved = read_state(body)
    complaint = text(body.get("complaint"))
    student = text(body.get("student_id"), 40) or "Unknown"
    location = text(body.get("location"), 60) or "Unknown"

    answer = ts.sort_ticket(complaint)
    if answer is None:
        return jsonify({"error": "Please type a complaint first."}), 400

    raw = current_raw(new_tickets)
    existing = ts.clean_tickets(raw)
    same = existing[(existing["student_id"] == student)
                    & (existing["clean_text"] == answer["clean_text"])]
    if len(same) > 0:
        return jsonify({"duplicate": str(same.iloc[0]["ticket_id"]), "answer": answer})

    ticket = {
        "ticket_id": ts.next_ticket_id(raw),
        "date_submitted": pd.Timestamp.now().strftime("%Y-%m-%d"),
        "student_id": student, "location": location, "complaint": complaint,
    }
    return jsonify({"ticket": ticket, "answer": answer})


if __name__ == "__main__":
    app.run(debug=True)
