"""
Campus Helpdesk Ticket Sorter - web version (Streamlit).

Run it locally:     streamlit run streamlit_app.py
Host it online:     deploy this folder on Streamlit Community Cloud
                    (main file: streamlit_app.py)

All sorting is done by ticket_sorter.py, which uses only NumPy and Pandas.
Complaints typed into the web app and "resolved" marks are kept per visitor
(in the browser session), so every visitor starts from the same 33 sample tickets.
"""
import numpy as np
import pandas as pd
import streamlit as st

import ticket_sorter as ts

st.set_page_config(page_title="Campus Helpdesk Ticket Sorter", page_icon="🎫",
                   layout="wide")

NAVY = "#1F3A5F"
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

EXPORT_COLUMNS = ["ticket_id", "date_submitted", "student_id", "location", "complaint",
                  "category", "department", "priority", "response_time"]


def explain(answer):
    """Turn the result of ts.sort_ticket() into easy steps (markdown list)."""
    counts = " | ".join(f"{SHORT_NAMES[c]} {n}" for c, n in answer["features"].items())
    if answer["category"] == "Other":
        category_line = "Category: **Other** (no keywords matched)"
    else:
        category_line = (f"Category: **{answer['category']}** "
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
        f"{urgent_text} − 1 × {len(minor)} minor{minor_text} = **{answer['score']}**",
        f"5. Priority: **{answer['priority']}** → respond "
        f"{answer['response_time'].lower()}",
    ])


def priority_badge(priority):
    bg, fg = PRIORITY_COLOURS[priority]
    return (f"<span style='background:{bg};color:{fg};padding:2px 10px;"
            f"border-radius:6px;font-weight:600'>{priority}</span>")


def colour_rows(row):
    bg, fg = PRIORITY_COLOURS[row["Priority"]]
    return [f"background-color: {bg}; color: {fg}"] * len(row)


# ---------------------------------------------------------------- data (per visitor)
@st.cache_data
def load_sample():
    return ts.read_csv(f"{ts.DATA_DIR}/{ts.DATASET_FILE}")


def init_state():
    st.session_state.setdefault("new_tickets", [])   # complaints typed by this visitor
    st.session_state.setdefault("resolved", set())   # ticket ids marked as resolved
    st.session_state.setdefault("example_number", 0)
    st.session_state.setdefault("last_result", None)
    st.session_state.setdefault("complaint", "")


def current_raw():
    sample = load_sample()
    if not st.session_state.new_tickets:
        return sample
    new = pd.DataFrame(st.session_state.new_tickets, columns=ts.COLUMNS)
    return pd.concat([sample, new], ignore_index=True)


def build_everything():
    raw = current_raw()
    tickets = ts.clean_tickets(raw)
    processed, X = ts.process(tickets)
    open_tickets = processed[~processed["ticket_id"].isin(st.session_state.resolved)]
    queue = ts.sort_queue(open_tickets)
    results = ts.evaluate(processed)
    return raw, processed, X, queue, results


# ---------------------------------------------------------------- callbacks
def fill_example():
    n = st.session_state.example_number
    st.session_state.complaint = EXAMPLES[n % len(EXAMPLES)]
    st.session_state.example_number = n + 1


def clear_form():
    st.session_state.complaint = ""
    st.session_state.last_result = None


def reset_demo():
    st.session_state.new_tickets = []
    st.session_state.resolved = set()
    clear_form()


# ---------------------------------------------------------------- page
init_state()
raw, processed, X, queue, results = build_everything()

st.markdown(
    f"<div style='background:{NAVY};padding:16px 22px;border-radius:10px;"
    f"margin-bottom:12px'><h2 style='color:white;margin:0'>Campus Helpdesk Ticket "
    f"Sorter</h2><p style='color:#C9D6EA;margin:4px 0 0 0'>Sorts student complaints by "
    f"category and priority, so urgent problems are fixed first</p></div>",
    unsafe_allow_html=True)

new_tab, queue_tab, perf_tab, about_tab = st.tabs(
    ["New Complaint", "Ticket Queue", "Model Performance", "How It Works"])

# ------------------------------------------------------------ tab 1: new complaint
with new_tab:
    left, right = st.columns([5, 6], gap="large")

    with left:
        st.subheader("Submit a complaint")
        st.caption("Type the complaint as a student would. The system will choose the "
                   "category, the department and the priority.")
        student = st.text_input("Student ID", value="STU2001")
        locations = sorted(set(raw["location"].dropna()))
        location = st.selectbox("Location", locations,
                                index=locations.index("Hostel A")
                                if "Hostel A" in locations else 0,
                                accept_new_options=True)
        st.text_area("Complaint", key="complaint", height=140)

        b1, b2, b3 = st.columns([1, 1, 1])
        sort_clicked = b1.button("Sort Ticket", type="primary", width="stretch")
        b2.button("Try an Example", on_click=fill_example, width="stretch")
        b3.button("Clear", on_click=clear_form, width="stretch")

        if sort_clicked:
            complaint = " ".join(st.session_state.complaint.split())
            answer = ts.sort_ticket(complaint)
            student = student.strip() or "Unknown"
            location = (location or "").strip() or "Unknown"
            if answer is None:
                st.warning("Please type a complaint first.")
            else:
                existing = ts.clean_tickets(raw)
                same = existing[(existing["student_id"] == student)
                                & (existing["clean_text"] == answer["clean_text"])]
                if len(same) > 0:
                    st.info(f"This student already submitted this complaint as "
                            f"{same.iloc[0]['ticket_id']}. Duplicates are not added to "
                            f"the queue again.")
                else:
                    ticket_id = ts.next_ticket_id(raw)
                    st.session_state.new_tickets.append({
                        "ticket_id": ticket_id,
                        "date_submitted": pd.Timestamp.now().strftime("%Y-%m-%d"),
                        "student_id": student, "location": location,
                        "complaint": complaint, "true_category": np.nan})
                    st.session_state.last_result = (ticket_id, answer)
                    st.rerun()  # rebuild the queue with the new ticket

    with right:
        st.subheader("Result")
        if st.session_state.last_result is None:
            st.info("Type a complaint and click **Sort Ticket**.")
        else:
            ticket_id, answer = st.session_state.last_result
            matches = queue.index[queue["ticket_id"] == ticket_id]
            position = f"{int(matches[0])} of {len(queue)}" if len(matches) else "-"
            rows = [("Ticket number", ticket_id), ("Category", answer["category"]),
                    ("Send to", answer["department"]),
                    ("Priority", priority_badge(answer["priority"])),
                    ("Respond", answer["response_time"]), ("Queue position", position)]
            table = "".join(f"<tr><td style='color:#555;padding:4px 24px 4px 0'>{k}</td>"
                            f"<td style='font-weight:600'>{v}</td></tr>" for k, v in rows)
            st.markdown(f"<table style='border:none'>{table}</table>",
                        unsafe_allow_html=True)
            st.markdown("**Why the system decided this**")
            st.markdown(explain(answer))

# ------------------------------------------------------------ tab 2: ticket queue
with queue_tab:
    c1, c2 = st.columns([2, 5])
    department = c1.selectbox("Show", ["All departments"] + list(ts.DEPARTMENTS.values()))
    shown = queue if department == "All departments" else \
        queue[queue["department"] == department]

    counts = shown["priority"].value_counts()
    m = c2.columns(5)
    m[0].metric("Open tickets", len(shown))
    m[1].metric("High", int(counts.get("High", 0)))
    m[2].metric("Medium", int(counts.get("Medium", 0)))
    m[3].metric("Low", int(counts.get("Low", 0)))
    m[4].metric("Resolved", len(st.session_state.resolved))

    display = pd.DataFrame({
        "#": shown.index,
        "Ticket": shown["ticket_id"],
        "Date": shown["date_submitted"].dt.strftime("%Y-%m-%d"),
        "Location": shown["location"],
        "Complaint": shown["complaint"],
        "Category": shown["category"],
        "Department": shown["department"],
        "Priority": shown["priority"],
    })
    st.dataframe(display.style.apply(colour_rows, axis=1), hide_index=True,
                 width="stretch", height=460)
    st.caption("High priority is red, Medium is yellow, Low is green. "
               "Position 1 is handled first.")

    a1, a2 = st.columns(2)
    with a1:
        st.markdown("**Ticket details**")
        pick = st.selectbox("Pick a ticket to see why it was sorted this way",
                            list(shown["ticket_id"]), index=None,
                            placeholder="Choose a ticket")
        if pick:
            row = processed[processed["ticket_id"] == pick].iloc[0]
            answer = ts.sort_ticket(row["complaint"])
            st.markdown(f"> {row['complaint']}\n\nDepartment: **{answer['department']}**")
            st.markdown(explain(answer))

    with a2:
        st.markdown("**Actions**")
        to_resolve = st.multiselect("Mark as resolved (removes from the queue)",
                                    list(shown["ticket_id"]))
        if st.button("Mark as Resolved", type="primary", disabled=not to_resolve):
            st.session_state.resolved.update(to_resolve)
            st.rerun()

        st.download_button("Export queue to CSV",
                           data=queue[EXPORT_COLUMNS].to_csv(index_label="queue_position"),
                           file_name="sorted_tickets.csv", mime="text/csv")
        st.button("Reset Demo Data", on_click=reset_demo,
                  help="Removes the complaints you typed and the resolved marks. "
                       "The 33 sample tickets stay.")

# ------------------------------------------------------------ tab 3: performance
with perf_tab:
    left, right = st.columns([1, 3])
    left.metric("Accuracy", f"{results['accuracy']:.1f}%")
    right.write(f"Accuracy: {results['correct']} of {results['total']} sample tickets "
                f"were put in the correct category. Only the sample tickets are used, "
                f"because they have a known correct answer (the label). New complaints "
                f"typed into the app have no label.")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Confusion matrix** (rows = correct, columns = predicted)")
        confusion = results["confusion"]
        names = sorted(set(confusion.index) | set(confusion.columns))
        confusion = confusion.reindex(index=names, columns=names, fill_value=0)
        confusion.index = [SHORT_NAMES[n] for n in names]
        confusion.columns = [SHORT_NAMES[n] for n in names]
        st.dataframe(confusion, width="stretch")
    with c2:
        st.markdown("**Open tickets by category and priority**")
        summary = pd.crosstab(queue["category"], queue["priority"], margins=True,
                              margins_name="Total")
        summary = summary.reindex(columns=["High", "Medium", "Low", "Total"],
                                  fill_value=0)
        st.dataframe(summary, width="stretch")

    st.markdown("**Tickets the system got wrong**")
    mistakes = results["mistakes"][["ticket_id", "complaint", "true_category", "category"]]
    mistakes.columns = ["Ticket", "Complaint", "Correct category", "System said"]
    st.dataframe(mistakes, hide_index=True, width="stretch")

    with st.expander("Feature matrix X (keyword counts, one row per ticket)"):
        st.dataframe(pd.DataFrame(X, columns=[SHORT_NAMES[c] for c in ts.CATEGORY_NAMES],
                                  index=processed["ticket_id"]),
                     width="stretch")

# ------------------------------------------------------------ tab 4: how it works
with about_tab:
    st.markdown("""
### How the Ticket Sorter works
Every complaint goes through the same five steps. This is the basic machine learning
pipeline: preprocessing, feature extraction, classification and evaluation.

**1. Cleaning (Pandas)**
The text is changed to lowercase, punctuation and extra spaces are removed, missing values
are filled, and empty or duplicate tickets are removed.

**2. Feature extraction (NumPy)**
For each of the 5 categories, the system counts how many of its keywords appear in the
complaint. Each ticket becomes 5 numbers. All tickets together form the feature matrix X.

**3. Classification (NumPy)**
The category with the highest keyword count wins (`np.argmax`). If no keyword matches,
the ticket is labelled Other. Each category is sent to its department.

**4. Priority (NumPy)**
Score = base points for the category + 2 for each urgent word (for example exam,
sparking, flooding) − 1 for each minor word (for example slow, request).
3 or more is High, 1–2 is Medium, 0 or less is Low.

**5. Sorting (Pandas)**
High priority first, then the oldest ticket first.

### Tools
NumPy and Pandas do all the data work and the machine learning steps. The web page is
built with Streamlit. No other machine learning library is used.

### Limitations
The rules are written by hand (a rule-based model, not a trained one). Spelling mistakes
such as "wify" are not recognised, and the system counts words without understanding
their meaning.
""")

st.caption(f"Sorting engine: NumPy {np.__version__} and Pandas {pd.__version__}  |  "
           f"Web page: Streamlit {st.__version__}")
