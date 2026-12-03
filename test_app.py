"""
Automatic test of the app window.

Run:  python test_app.py
The app opens for a few seconds while the test clicks every feature.
It uses a temporary copy of the data, so the real data folder is not changed.
"""
import os
import shutil
import sys
import tempfile
from tkinter import filedialog, messagebox

import pandas as pd

import desktop_app as app_module

passed = 0
failed = 0
popups = []

# Record pop-up messages instead of waiting for a click
messagebox.showinfo = lambda title, message, **k: popups.append(("info", title, message))
messagebox.showwarning = lambda title, message, **k: popups.append(("warning", title, message))
messagebox.showerror = lambda title, message, **k: popups.append(("error", title, message))
messagebox.askyesno = lambda title, message, **k: popups.append(("ask", title, message)) or True


def check(name, condition):
    global passed, failed
    if condition:
        passed = passed + 1
        print("PASS  " + name)
    else:
        failed = failed + 1
        print("FAIL  " + name)


def rows(tree):
    return tree.get_children()


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    data = tempfile.mkdtemp()
    shutil.copy(os.path.join(here, "data", "campus_tickets.csv"), data)
    app = app_module.App(data_dir=data)
    app.update()
    print("Campus Helpdesk Ticket Sorter - app window test")
    print("-" * 60)
    try:
        check("App opens with 30 tickets in the queue", len(rows(app.queue_tree)) == 30)
        check("Accuracy is shown as 93.3%", app.accuracy_label.cget("text") == "93.3%")
        check("Mistakes table lists T031 and T032",
              [app.mistakes_tree.item(i)["values"][0] for i in rows(app.mistakes_tree)]
              == ["T031", "T032"])

        # Sort a new complaint
        app.student_var.set("STU2001")
        app.location_var.set("Library")
        app.complaint_box.insert("1.0", "There is no electricity in the library and I have "
                                        "an exam tomorrow")
        app.sort_complaint()
        app.update()
        check("New complaint -> Electricity",
              app.result_values["category"].cget("text") == "Electricity")
        check("New complaint -> High priority",
              app.result_values["priority"].cget("text").strip() == "High")
        check("New complaint gets ticket number T034",
              app.result_values["ticket"].cget("text") == "T034")
        check("New ticket joins the queue (31 tickets)", len(rows(app.queue_tree)) == 31)
        check("New ticket is saved to a file",
              os.path.exists(os.path.join(data, "new_tickets.csv")))
        explanation = app.explain_box.get("1.0", "end")
        check("Explanation shows the keyword and the urgent word",
              "electricity" in explanation and "exam" in explanation)

        # Same complaint again
        count = len(popups)
        app.sort_complaint()
        check("The same complaint again is blocked as a duplicate",
              len(popups) == count + 1 and popups[-1][1] == "Duplicate complaint"
              and len(rows(app.queue_tree)) == 31)

        # Empty complaint
        app.clear_form()
        app.sort_complaint()
        check("An empty complaint shows a warning", popups[-1][0] == "warning")

        # Example button
        app.fill_example()
        check("'Try an Example' fills the complaint box",
              len(app.complaint_box.get("1.0", "end").strip()) > 10)

        # Queue
        check("First in the queue is the sparking socket (T002)", rows(app.queue_tree)[0] == "T002")
        app.queue_tree.focus("T002")
        app.show_details()
        check("Double-clicking a ticket explains it",
              popups[-1][1] == "Ticket T002" and "sparking" in popups[-1][2])

        app.filter_var.set("Electrical Services")
        app.fill_queue_table()
        departments = [app.queue_tree.item(i)["values"][6] for i in rows(app.queue_tree)]
        check("The department filter works",
              len(departments) == 8 and set(departments) == {"Electrical Services"})
        app.filter_var.set("All departments")
        app.fill_queue_table()

        app.queue_tree.selection_set("T034")
        app.mark_resolved()
        check("A resolved ticket leaves the queue",
              "T034" not in rows(app.queue_tree) and len(rows(app.queue_tree)) == 30)
        check("The summary counts 1 resolved ticket",
              "Resolved: 1" in app.summary_label.cget("text"))

        # Export
        export_path = os.path.join(data, "export.csv")
        filedialog.asksaveasfilename = lambda **k: export_path
        app.export_csv()
        exported = pd.read_csv(export_path)
        check("Export saves the queue as a CSV file",
              len(exported) == 30 and exported.loc[0, "ticket_id"] == "T002")

        # Reset
        app.reset_demo()
        check("Reset brings back the 30 sample tickets",
              len(rows(app.queue_tree)) == 30
              and not os.path.exists(os.path.join(data, "new_tickets.csv")))
    finally:
        app.destroy()
        shutil.rmtree(data, ignore_errors=True)

    print("-" * 60)
    print(f"{passed} passed, {failed} failed")
    return failed


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
