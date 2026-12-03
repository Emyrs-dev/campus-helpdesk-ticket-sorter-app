"""
Automatic tests for the Campus Helpdesk Ticket Sorter.

Run:  python test_ticket_sorter.py
Each check prints PASS or FAIL. They confirm the system gives the results
described in the report.
"""
import os
import shutil
import sys
import tempfile

import ticket_sorter as ts

passed = 0
failed = 0


def check(name, condition):
    global passed, failed
    if condition:
        passed = passed + 1
        print("PASS  " + name)
    else:
        failed = failed + 1
        print("FAIL  " + name)


# New complaints the system has never seen: [complaint, expected category, expected priority]
NEW_COMPLAINTS = [
    ["URGENT!!! The socket in my room is sparking and there is smoke", "Electricity", "High"],
    ["The hostel shower has no water and the sink is blocked", "Hostel Maintenance", "Medium"],
    ["I can't access the internet in my room, the router lights are off", "Network Issue",
     "Medium"],
    ["Registration portal won't let me add/drop courses before the deadline",
     "Course Registration", "High"],
    ["My password reset link on the student portal has expired", "Student Portal", "Medium"],
    ["Suggestion: the library wifi is slow sometimes in the evening", "Network Issue", "Low"],
    ["The basketball court needs new nets", "Other", "Low"],
    ["Electric socket in Hostel B room 3 gave me a shock", "Electricity", "High"],
    ["The light in my room keeps flickering", "Electricity", "Medium"],
]


def main():
    print("Campus Helpdesk Ticket Sorter - automatic tests")
    print("-" * 60)

    # Dataset and cleaning
    raw = ts.read_csv(os.path.join(ts.DATA_DIR, ts.DATASET_FILE))
    check("Dataset has 33 tickets", len(raw) == 33)
    tickets = ts.clean_tickets(raw)
    check("Cleaning leaves 30 tickets (2 empty and 1 duplicate removed)", len(tickets) == 30)
    check("Duplicate T011 was removed", "T011" not in set(tickets["ticket_id"]))
    check("Missing locations became 'Unknown'", (tickets["location"] == "Unknown").sum() == 2)
    check("Text cleaning works", ts.clean_text("  WiFi is DOWN!!  ") == "wifi is down")
    check("Whole-word matching: 'fan' is not found in 'fantastic'",
          ts.find_keywords("the library is fantastic", ts.CATEGORY_KEYWORDS["Electricity"]) == [])

    # Features, classification, priority
    processed, X = ts.process(tickets)
    check("Feature matrix X is 30 x 5", X.shape == (30, 5))
    counts = processed["priority"].value_counts()
    check("Priorities are 9 High, 16 Medium, 5 Low",
          (counts["High"], counts["Medium"], counts["Low"]) == (9, 16, 5))
    queue = ts.sort_queue(processed)
    check("Queue starts with the 9 High tickets", list(queue["priority"].head(9)) == ["High"] * 9)
    check("Sparking socket (T002) is first in the queue", queue.loc[1, "ticket_id"] == "T002")

    # Evaluation
    results = ts.evaluate(processed)
    check("Accuracy is 93.3% (28 of 30)",
          results["correct"] == 28 and results["total"] == 30
          and round(results["accuracy"], 1) == 93.3)
    check("The two mistakes are T031 and T032",
          list(results["mistakes"]["ticket_id"]) == ["T031", "T032"])

    # New complaints
    for complaint, category, priority in NEW_COMPLAINTS:
        answer = ts.sort_ticket(complaint)
        check(f"New complaint -> {category} / {priority}: \"{complaint[:40]}...\"",
              answer["category"] == category and answer["priority"] == priority)
    check("A blank complaint is rejected", ts.sort_ticket("     ") is None)

    # Saving, resolving and resetting (in a temporary folder, so real data is not changed)
    folder = tempfile.mkdtemp()
    try:
        shutil.copy(os.path.join(ts.DATA_DIR, ts.DATASET_FILE), folder)
        new_id = ts.next_ticket_id(ts.load_dataset(folder))
        check("Next ticket number is T034", new_id == "T034")
        ts.save_new_ticket({"ticket_id": new_id, "date_submitted": "2026-12-01",
                            "student_id": "STU9999", "location": "Library",
                            "complaint": "No internet in the library", "true_category": ""},
                           folder)
        all_tickets = ts.clean_tickets(ts.load_dataset(folder))
        check("A saved complaint appears in the data", new_id in set(all_tickets["ticket_id"]))
        ts.save_resolved("T002", folder)
        check("A resolved ticket is remembered", ts.load_resolved(folder) == {"T002"})
        ts.reset_demo(folder)
        check("Reset brings back the original 33 tickets", len(ts.load_dataset(folder)) == 33)
    finally:
        shutil.rmtree(folder)

    print("-" * 60)
    print(f"{passed} passed, {failed} failed")
    return failed


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
