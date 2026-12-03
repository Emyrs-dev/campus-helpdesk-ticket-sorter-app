"""
Campus Helpdesk Ticket Sorter - desktop application.

Start it by double-clicking Run_Ticket_Sorter.bat, or run:  python desktop_app.py

The window is built with tkinter, which comes with Python.
All sorting is done by ticket_sorter.py, which uses only NumPy and Pandas.
"""
import ctypes
import sys
import tkinter as tk
from tkinter import filedialog, font, messagebox, ttk

try:
    import numpy as np
    import pandas as pd
except ImportError:
    _root = tk.Tk()
    _root.withdraw()
    messagebox.showerror(
        "NumPy and Pandas are missing",
        "This app needs NumPy and Pandas.\n\n"
        "Double-click Run_Ticket_Sorter.bat to install them automatically,\n"
        "or run:  python -m pip install numpy pandas")
    sys.exit(1)

import ticket_sorter as ts

# Colours
NAVY = "#1F3A5F"
LIGHT = "#F4F6FA"
PRIORITY_COLOURS = {  # background, text
    "High": ("#F6D5D8", "#8B1A2B"),
    "Medium": ("#FCEFC7", "#7A5600"),
    "Low": ("#D6EEDC", "#1E6B3A"),
}

EXAMPLES = [
    "There is no electricity in the library and I have an exam tomorrow",
    "My hostel door lock is broken and I cannot lock it",
    "I cannot login to the student portal",
    "Water is leaking from the bathroom pipe",
    "The WiFi in my hostel room is very slow",
    "Registration portal won't let me add/drop courses before the deadline",
    "The canteen food is too salty",
]

SHORT_NAMES = {"Network Issue": "Network", "Hostel Maintenance": "Hostel",
               "Electricity": "Electricity", "Course Registration": "Registration",
               "Student Portal": "Portal", "Other": "Other"}


def explain(answer):
    """Turn the result of ts.sort_ticket() into easy sentences."""
    counts = " | ".join(f"{SHORT_NAMES[c]} {n}" for c, n in answer["features"].items())
    if answer["category"] == "Other":
        category_line = "Category: Other (no keywords matched)"
    else:
        category_line = (f"Category: {answer['category']} "
                         f"(keywords found: {', '.join(answer['keywords'])})")
    urgent = answer["urgent_words"]
    minor = answer["minor_words"]
    urgent_text = f" ({', '.join(urgent)})" if urgent else ""
    minor_text = f" ({', '.join(minor)})" if minor else ""
    return "\n".join([
        f"1. Cleaned text: \"{answer['clean_text']}\"",
        f"2. Keyword counts (features): {counts}",
        f"3. {category_line}",
        f"4. Priority score: base {answer['base_points']} + 2 × {len(urgent)} urgent"
        f"{urgent_text} − 1 × {len(minor)} minor{minor_text} = {answer['score']}",
        f"5. Priority: {answer['priority']} → respond {answer['response_time'].lower()}",
    ])


class App(tk.Tk):
    def __init__(self, data_dir=ts.DATA_DIR):
        super().__init__()
        self.data_dir = data_dir
        self.example_number = 0

        # Size everything for the screen's DPI
        self.scale = float(self.tk.call("tk", "scaling")) / (96 / 72)
        width = min(self.px(1200), self.winfo_screenwidth() - 40)
        height = min(self.px(740), self.winfo_screenheight() - 80)
        self.geometry(f"{width}x{height}")
        self.minsize(self.px(980), self.px(620))
        self.title("Campus Helpdesk Ticket Sorter")
        self.configure(bg=LIGHT)

        self.setup_style()
        self.build_header()

        self.status = ttk.Label(self, style="Status.TLabel",
                                text=f"Sorting engine: NumPy {np.__version__} and Pandas "
                                     f"{pd.__version__}   |   Window: tkinter")
        self.status.pack(side="bottom", fill="x", padx=self.px(12), pady=self.px(6))

        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=self.px(12), pady=(self.px(8), 0))
        self.new_tab = ttk.Frame(self.tabs, padding=self.px(16))
        self.queue_tab = ttk.Frame(self.tabs, padding=self.px(12))
        self.perf_tab = ttk.Frame(self.tabs, padding=self.px(16))
        self.about_tab = ttk.Frame(self.tabs, padding=self.px(16))
        self.tabs.add(self.new_tab, text="  New Complaint  ")
        self.tabs.add(self.queue_tab, text="  Ticket Queue  ")
        self.tabs.add(self.perf_tab, text="  Model Performance  ")
        self.tabs.add(self.about_tab, text="  How It Works  ")

        self.build_new_tab()
        self.build_queue_tab()
        self.build_performance_tab()
        self.build_about_tab()

        self.refresh()

    # ------------------------------------------------------------ helpers
    def px(self, value):
        return int(value * self.scale)

    def setup_style(self):
        font.nametofont("TkDefaultFont").configure(family="Segoe UI", size=10)
        font.nametofont("TkTextFont").configure(family="Segoe UI", size=10)
        line = font.Font(family="Segoe UI", size=10).metrics("linespace")

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", background=LIGHT)
        style.configure("TFrame", background=LIGHT)
        style.configure("Card.TFrame", background="white", relief="solid", borderwidth=1)
        style.configure("TLabel", background=LIGHT)
        style.configure("Card.TLabel", background="white")
        style.configure("CardTitle.TLabel", background="white", foreground=NAVY,
                        font=("Segoe UI", 13, "bold"))
        style.configure("Field.TLabel", background="white", foreground="#555555",
                        font=("Segoe UI", 10))
        style.configure("Value.TLabel", background="white", font=("Segoe UI", 11, "bold"))
        style.configure("Big.TLabel", foreground=NAVY, font=("Segoe UI", 26, "bold"))
        style.configure("Section.TLabel", foreground=NAVY, font=("Segoe UI", 12, "bold"))
        style.configure("Status.TLabel", foreground="#666666", font=("Segoe UI", 9))
        style.configure("TNotebook", background=LIGHT)
        style.configure("TNotebook.Tab", font=("Segoe UI", 10, "bold"), padding=(8, 5))
        style.map("TNotebook.Tab", background=[("selected", "white")])
        style.configure("Accent.TButton", background=NAVY, foreground="white",
                        font=("Segoe UI", 10, "bold"), padding=(14, 6))
        style.map("Accent.TButton", background=[("active", "#2D5286")])
        style.configure("TButton", padding=(10, 5))
        style.configure("Treeview", rowheight=line + self.px(10), font=("Segoe UI", 10))
        style.configure("Treeview.Heading", background=NAVY, foreground="white",
                        font=("Segoe UI", 10, "bold"))
        style.map("Treeview.Heading", background=[("active", "#2D5286")])

    def build_header(self):
        header = tk.Frame(self, bg=NAVY)
        header.pack(fill="x")
        tk.Label(header, text="Campus Helpdesk Ticket Sorter", bg=NAVY, fg="white",
                 font=("Segoe UI", 18, "bold")).pack(anchor="w", padx=self.px(16),
                                                    pady=(self.px(10), 0))
        tk.Label(header, bg=NAVY, fg="#C9D6EA", font=("Segoe UI", 10),
                 text="Sorts student complaints by category and priority, so urgent "
                      "problems are fixed first").pack(anchor="w", padx=self.px(16),
                                                       pady=(0, self.px(10)))

    def make_tree(self, parent, columns, height=10):
        """A table with a scrollbar. columns = [(name, heading, width), ...]"""
        frame = ttk.Frame(parent)
        tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings",
                            height=height)
        for name, heading, width in columns:
            tree.heading(name, text=heading)
            tree.column(name, width=self.px(width), minwidth=self.px(40),
                        anchor="center" if width < 100 else "w")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        for priority, (bg, fg) in PRIORITY_COLOURS.items():
            tree.tag_configure(priority, background=bg)
        tree.tag_configure("odd", background="white")
        tree.tag_configure("even", background="#EEF2F8")
        return frame, tree

    # ------------------------------------------------------------ tab 1: new complaint
    def build_new_tab(self):
        tab = self.new_tab
        tab.columnconfigure(0, weight=5, uniform="half")
        tab.columnconfigure(1, weight=6, uniform="half")
        tab.rowconfigure(0, weight=1)

        form = ttk.Frame(tab, style="Card.TFrame", padding=self.px(16))
        form.grid(row=0, column=0, sticky="nsew", padx=(0, self.px(12)))
        ttk.Label(form, text="Submit a complaint", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(form, style="Field.TLabel", wraplength=self.px(420),
                  text="Type the complaint as a student would. The system will choose the "
                       "category, the department and the priority.").pack(anchor="w",
                                                                         pady=(2, 12))

        ttk.Label(form, text="Student ID", style="Field.TLabel").pack(anchor="w")
        self.student_var = tk.StringVar(value="STU2001")
        ttk.Entry(form, textvariable=self.student_var).pack(fill="x", pady=(2, 10))

        ttk.Label(form, text="Location", style="Field.TLabel").pack(anchor="w")
        self.location_var = tk.StringVar(value="Hostel A")
        self.location_box = ttk.Combobox(form, textvariable=self.location_var)
        self.location_box.pack(fill="x", pady=(2, 10))

        ttk.Label(form, text="Complaint", style="Field.TLabel").pack(anchor="w")
        self.complaint_box = tk.Text(form, height=6, wrap="word", font=("Segoe UI", 11),
                                     relief="solid", borderwidth=1, padx=8, pady=6)
        self.complaint_box.pack(fill="both", expand=True, pady=(2, 12))

        buttons = ttk.Frame(form, style="Card.TFrame")
        buttons.configure(borderwidth=0)
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Sort Ticket", style="Accent.TButton",
                   command=self.sort_complaint).pack(side="left")
        ttk.Button(buttons, text="Try an Example", command=self.fill_example).pack(
            side="left", padx=8)
        ttk.Button(buttons, text="Clear", command=self.clear_form).pack(side="left")

        result = ttk.Frame(tab, style="Card.TFrame", padding=self.px(16))
        result.grid(row=0, column=1, sticky="nsew")
        result.columnconfigure(1, weight=1)
        ttk.Label(result, text="Result", style="CardTitle.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))

        self.result_values = {}
        fields = [("ticket", "Ticket number"), ("category", "Category"),
                  ("department", "Send to"), ("priority", "Priority"),
                  ("response", "Respond"), ("position", "Queue position")]
        for row, (key, label) in enumerate(fields, start=1):
            ttk.Label(result, text=label, style="Field.TLabel").grid(
                row=row, column=0, sticky="w", pady=4, padx=(0, 16))
            value = tk.Label(result, text="-", bg="white", anchor="w",
                             font=("Segoe UI", 11, "bold"))
            value.grid(row=row, column=1, sticky="w", pady=4)
            self.result_values[key] = value

        ttk.Label(result, text="Why the system decided this", style="Field.TLabel").grid(
            row=len(fields) + 1, column=0, columnspan=2, sticky="w", pady=(14, 4))
        self.explain_box = tk.Text(result, height=7, wrap="word", font=("Segoe UI", 10),
                                   relief="flat", bg=LIGHT, padx=10, pady=8)
        self.explain_box.grid(row=len(fields) + 2, column=0, columnspan=2, sticky="nsew")
        result.rowconfigure(len(fields) + 2, weight=1)
        self.set_explanation("Type a complaint and click Sort Ticket.")

    def set_explanation(self, text):
        self.explain_box.configure(state="normal")
        self.explain_box.delete("1.0", "end")
        self.explain_box.insert("1.0", text)
        self.explain_box.configure(state="disabled")

    def fill_example(self):
        text = EXAMPLES[self.example_number % len(EXAMPLES)]
        self.example_number = self.example_number + 1
        self.complaint_box.delete("1.0", "end")
        self.complaint_box.insert("1.0", text)

    def clear_form(self):
        self.complaint_box.delete("1.0", "end")
        for value in self.result_values.values():
            value.configure(text="-", bg="white", fg="black")
        self.set_explanation("Type a complaint and click Sort Ticket.")

    def sort_complaint(self):
        complaint = " ".join(self.complaint_box.get("1.0", "end").split())
        answer = ts.sort_ticket(complaint)
        if answer is None:
            messagebox.showwarning("Empty complaint", "Please type a complaint first.")
            return
        student = self.student_var.get().strip() or "Unknown"
        location = self.location_var.get().strip() or "Unknown"

        # Same student + same complaint = duplicate (not added again)
        raw = ts.load_dataset(self.data_dir)
        existing = ts.clean_tickets(raw)
        same = existing[(existing["student_id"] == student)
                        & (existing["clean_text"] == answer["clean_text"])]
        if len(same) > 0:
            messagebox.showinfo("Duplicate complaint",
                                f"This student already submitted this complaint as "
                                f"{same.iloc[0]['ticket_id']}.\nDuplicates are not added "
                                f"to the queue again.")
            return

        ticket_id = ts.next_ticket_id(raw)
        ts.save_new_ticket({"ticket_id": ticket_id,
                            "date_submitted": pd.Timestamp.now().strftime("%Y-%m-%d"),
                            "student_id": student, "location": location,
                            "complaint": complaint, "true_category": ""}, self.data_dir)
        self.refresh()
        self.show_result(ticket_id, answer)

    def show_result(self, ticket_id, answer):
        bg, fg = PRIORITY_COLOURS[answer["priority"]]
        matches = self.queue.index[self.queue["ticket_id"] == ticket_id]
        position = f"{int(matches[0])} of {len(self.queue)}" if len(matches) else "-"
        self.result_values["ticket"].configure(text=ticket_id)
        self.result_values["category"].configure(text=answer["category"])
        self.result_values["department"].configure(text=answer["department"])
        self.result_values["priority"].configure(text=f"  {answer['priority']}  ", bg=bg,
                                                 fg=fg)
        self.result_values["response"].configure(text=answer["response_time"])
        self.result_values["position"].configure(text=position)
        self.set_explanation(explain(answer))

    # ------------------------------------------------------------ tab 2: ticket queue
    def build_queue_tab(self):
        tab = self.queue_tab
        top = ttk.Frame(tab)
        top.pack(fill="x", pady=(0, 8))
        ttk.Label(top, text="Show:").pack(side="left")
        self.filter_var = tk.StringVar(value="All departments")
        filter_box = ttk.Combobox(top, textvariable=self.filter_var, state="readonly",
                                  width=28,
                                  values=["All departments"] + list(ts.DEPARTMENTS.values()))
        filter_box.pack(side="left", padx=(6, 16))
        filter_box.bind("<<ComboboxSelected>>", lambda event: self.fill_queue_table())
        self.summary_label = ttk.Label(top, font=("Segoe UI", 10, "bold"))
        self.summary_label.pack(side="left")

        ttk.Button(top, text="Reset Demo Data", command=self.reset_demo).pack(side="right")
        ttk.Button(top, text="Export to CSV", command=self.export_csv).pack(side="right",
                                                                            padx=6)
        ttk.Button(top, text="Mark as Resolved", style="Accent.TButton",
                   command=self.mark_resolved).pack(side="right")

        columns = [("pos", "#", 44), ("ticket_id", "Ticket", 66), ("date", "Date", 92),
                   ("location", "Location", 130), ("complaint", "Complaint", 400),
                   ("category", "Category", 150), ("department", "Department", 180),
                   ("priority", "Priority", 80)]
        frame, self.queue_tree = self.make_tree(tab, columns, height=14)
        frame.pack(fill="both", expand=True)
        self.queue_tree.bind("<Double-1>", self.show_details)
        ttk.Label(tab, style="Status.TLabel",
                  text="Double-click a ticket to see why it was sorted this way. "
                       "High priority is red, Medium is yellow, Low is green.").pack(
            anchor="w", pady=(6, 0))

    def fill_queue_table(self):
        tree = self.queue_tree
        tree.delete(*tree.get_children())
        queue = self.queue
        if self.filter_var.get() != "All departments":
            queue = queue[queue["department"] == self.filter_var.get()]
        for position, row in queue.iterrows():
            tree.insert("", "end", iid=row["ticket_id"], tags=(row["priority"],), values=(
                position, row["ticket_id"], row["date_submitted"].strftime("%Y-%m-%d"),
                row["location"], row["complaint"], row["category"], row["department"],
                row["priority"]))
        counts = queue["priority"].value_counts()
        self.summary_label.configure(
            text=f"Open tickets: {len(queue)}    High: {counts.get('High', 0)}    "
                 f"Medium: {counts.get('Medium', 0)}    Low: {counts.get('Low', 0)}    "
                 f"Resolved: {len(self.resolved)}")

    def show_details(self, event=None):
        ticket_id = self.queue_tree.focus()
        if not ticket_id:
            return
        row = self.processed[self.processed["ticket_id"] == ticket_id].iloc[0]
        answer = ts.sort_ticket(row["complaint"])
        messagebox.showinfo(f"Ticket {ticket_id}",
                            f"\"{row['complaint']}\"\n\nDepartment: {answer['department']}"
                            f"\n\n{explain(answer)}")

    def mark_resolved(self):
        selected = self.queue_tree.selection()
        if not selected:
            messagebox.showinfo("Mark as resolved", "Click a ticket in the table first.")
            return
        names = ", ".join(selected)
        if messagebox.askyesno("Mark as resolved",
                               f"Mark {names} as resolved and remove from the queue?"):
            for ticket_id in selected:
                ts.save_resolved(ticket_id, self.data_dir)
            self.refresh()

    def export_csv(self):
        path = filedialog.asksaveasfilename(
            title="Save the sorted queue", defaultextension=".csv",
            initialfile="sorted_tickets.csv", filetypes=[("CSV file", "*.csv")])
        if not path:
            return
        columns = ["ticket_id", "date_submitted", "student_id", "location", "complaint",
                   "category", "department", "priority", "response_time"]
        self.queue[columns].to_csv(path, index_label="queue_position")
        messagebox.showinfo("Saved", f"The sorted queue was saved to:\n{path}\n\n"
                                     f"You can open it in Excel.")

    def reset_demo(self):
        if messagebox.askyesno("Reset demo data",
                               "Remove the complaints typed into the app and the resolved "
                               "marks?\n\nThe 33 sample tickets will stay."):
            ts.reset_demo(self.data_dir)
            self.refresh()
            self.clear_form()

    # ------------------------------------------------------------ tab 3: performance
    def build_performance_tab(self):
        tab = self.perf_tab
        tab.columnconfigure(0, weight=1)
        tab.columnconfigure(1, weight=1)
        tab.rowconfigure(2, weight=1)

        top = ttk.Frame(tab)
        top.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.accuracy_label = ttk.Label(top, style="Big.TLabel")
        self.accuracy_label.pack(side="left")
        self.accuracy_note = ttk.Label(top, wraplength=self.px(760), justify="left")
        self.accuracy_note.pack(side="left", padx=self.px(18))

        ttk.Label(tab, text="Confusion matrix (rows = correct, columns = predicted)",
                  style="Section.TLabel").grid(row=1, column=0, sticky="w",
                                               pady=(self.px(14), 4))
        self.confusion_frame = ttk.Frame(tab)
        self.confusion_frame.grid(row=2, column=0, sticky="nsew", padx=(0, 12))

        ttk.Label(tab, text="Open tickets by category and priority",
                  style="Section.TLabel").grid(row=1, column=1, sticky="w",
                                               pady=(self.px(14), 4))
        columns = [("category", "Category", 170), ("High", "High", 70),
                   ("Medium", "Medium", 70), ("Low", "Low", 70), ("All", "Total", 70)]
        frame, self.summary_tree = self.make_tree(tab, columns, height=7)
        frame.grid(row=2, column=1, sticky="nsew")

        ttk.Label(tab, text="Tickets the system got wrong", style="Section.TLabel").grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(self.px(14), 4))
        columns = [("ticket_id", "Ticket", 70), ("complaint", "Complaint", 460),
                   ("actual", "Correct category", 170), ("predicted", "System said", 170)]
        frame, self.mistakes_tree = self.make_tree(tab, columns, height=3)
        frame.grid(row=4, column=0, columnspan=2, sticky="nsew")

    def fill_performance(self):
        r = self.results
        self.accuracy_label.configure(text=f"{r['accuracy']:.1f}%")
        self.accuracy_note.configure(
            text=f"Accuracy: {r['correct']} of {r['total']} sample tickets were put in the "
                 f"correct category. Only the sample tickets are used, because they have a "
                 f"known correct answer (the label). New complaints typed into the app have "
                 f"no label.")

        # Confusion matrix: rebuild the table because its columns can change
        for child in self.confusion_frame.winfo_children():
            child.destroy()
        confusion = r["confusion"]
        names = sorted(set(confusion.index) | set(confusion.columns))
        confusion = confusion.reindex(index=names, columns=names, fill_value=0)
        columns = [("actual", "Correct \\ Predicted", 150)] + [
            (f"c{i}", SHORT_NAMES[n], 86) for i, n in enumerate(names)]
        frame, tree = self.make_tree(self.confusion_frame, columns, height=7)
        frame.pack(fill="both", expand=True)
        for i, actual in enumerate(names):
            values = [SHORT_NAMES[actual]] + [int(confusion.loc[actual, p]) for p in names]
            tree.insert("", "end", values=values, tags=("odd" if i % 2 else "even",))

        tree = self.summary_tree
        tree.delete(*tree.get_children())
        summary = pd.crosstab(self.queue["category"], self.queue["priority"], margins=True)
        summary = summary.reindex(columns=["High", "Medium", "Low", "All"], fill_value=0)
        for i, (category, row) in enumerate(summary.iterrows()):
            label = "Total" if category == "All" else category
            tree.insert("", "end", values=[label] + [int(v) for v in row],
                        tags=("odd" if i % 2 else "even",))

        tree = self.mistakes_tree
        tree.delete(*tree.get_children())
        for i, (_, row) in enumerate(r["mistakes"].iterrows()):
            tree.insert("", "end", tags=("odd" if i % 2 else "even",), values=(
                row["ticket_id"], row["complaint"], row["true_category"], row["category"]))

    # ------------------------------------------------------------ tab 4: how it works
    def build_about_tab(self):
        text = tk.Text(self.about_tab, wrap="word", relief="flat", bg="white", padx=20,
                       pady=16, font=("Segoe UI", 11))
        text.pack(fill="both", expand=True)
        text.tag_configure("title", font=("Segoe UI", 14, "bold"), foreground=NAVY,
                           spacing3=6)
        text.tag_configure("step", font=("Segoe UI", 11, "bold"), spacing1=8)
        sections = [
            ("title", "How the Ticket Sorter works\n"),
            ("", "Every complaint goes through the same five steps. This is the basic "
                 "machine learning pipeline: preprocessing, feature extraction, "
                 "classification and evaluation.\n"),
            ("step", "1. Cleaning (Pandas)\n"),
            ("", "The text is changed to lowercase, punctuation and extra spaces are "
                 "removed, missing values are filled, and empty or duplicate tickets are "
                 "removed.\n"),
            ("step", "2. Feature extraction (NumPy)\n"),
            ("", "For each of the 5 categories, the system counts how many of its keywords "
                 "appear in the complaint. Each ticket becomes 5 numbers. All tickets "
                 "together form the feature matrix X.\n"),
            ("step", "3. Classification (NumPy)\n"),
            ("", "The category with the highest keyword count wins (np.argmax). If no "
                 "keyword matches, the ticket is labelled Other. Each category is sent to "
                 "its department.\n"),
            ("step", "4. Priority (NumPy)\n"),
            ("", "Score = base points for the category + 2 for each urgent word (for "
                 "example exam, sparking, flooding) − 1 for each minor word (for example "
                 "slow, request). 3 or more is High, 1–2 is Medium, 0 or less is Low.\n"),
            ("step", "5. Sorting (Pandas)\n"),
            ("", "High priority first, then the oldest ticket first.\n"),
            ("title", "\nTools\n"),
            ("", "NumPy and Pandas do all the data work and the machine learning steps. "
                 "The window uses tkinter, which comes with Python. No other machine "
                 "learning library is used.\n"),
            ("title", "\nLimitations\n"),
            ("", "The rules are written by hand (a rule-based model, not a trained one). "
                 "Spelling mistakes such as \"wify\" are not recognised, and the system "
                 "counts words without understanding their meaning.\n"),
        ]
        for tag, content in sections:
            text.insert("end", content, tag)
        text.configure(state="disabled")

    # ------------------------------------------------------------ refresh everything
    def refresh(self):
        raw = ts.load_dataset(self.data_dir)
        tickets = ts.clean_tickets(raw)
        self.processed, self.X = ts.process(tickets)
        self.resolved = ts.load_resolved(self.data_dir)
        # ~ means NOT: keep tickets that are not resolved
        open_tickets = self.processed[~self.processed["ticket_id"].isin(self.resolved)]
        self.queue = ts.sort_queue(open_tickets)
        self.results = ts.evaluate(self.processed)

        locations = sorted(set(raw["location"].dropna()))
        self.location_box.configure(values=locations)
        self.fill_queue_table()
        self.fill_performance()


def main():
    # Sharp text on high-resolution Windows screens
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
