==============================================================
  CAMPUS HELPDESK TICKET SORTER
  A machine learning project built with NumPy and Pandas
==============================================================

WHAT IT DOES
------------
The app reads student complaints (helpdesk "tickets") and:
  1. puts each one in a category: Network Issue, Hostel Maintenance,
     Electricity, Course Registration, Student Portal, or Other
  2. sends it to the right department
  3. gives it a priority: High, Medium or Low
  4. sorts all tickets so the most urgent problems are fixed first


WEB VERSION (STREAMLIT) - FOR HOSTING ONLINE
--------------------------------------------
  Run locally:   python -m pip install -r requirements.txt
                 streamlit run streamlit_app.py
  Host online (Streamlit Community Cloud, free):
    1. Put this folder in a GitHub repository (streamlit_app.py,
       ticket_sorter.py, requirements.txt and data/ must be in it).
    2. Go to https://share.streamlit.io, sign in with GitHub,
       click "Create app", choose the repository and branch,
       and set the main file to  streamlit_app.py
    3. Click Deploy. The app gets a public link to submit.
  In the web version, complaints you type and "resolved" marks are
  kept for your browser session only, so every visitor starts from
  the same 33 sample tickets. "Export queue to CSV" downloads a file.


WEB VERSION (VERCEL) - FLASK
---------------------------
  Streamlit cannot run on Vercel, so there is a second web version made
  for Vercel: a small Flask server (server.py) that uses the same
  ticket_sorter.py engine, and one web page (public/index.html).
  Vercel reads its libraries from pyproject.toml.
  Run locally:   python -m pip install numpy pandas flask
                 python server.py         -> open http://127.0.0.1:5000
  Host online:   import the GitHub repository at https://vercel.com/new
                 (Flask is detected automatically) and click Deploy.
  Complaints you type and "resolved" marks are saved in your browser.


HOW TO START THE DESKTOP APP (Windows)
------------------------------
  1. Python 3 must be installed (https://www.python.org/downloads/).
     During installation, tick "Add python.exe to PATH".
  2. Double-click   Run_Ticket_Sorter.bat
     The first time, it installs NumPy and Pandas automatically
     (this needs internet and happens only once).
  3. The app window opens.

Other ways to run it (in a terminal, inside this folder):
  python -m pip install -r requirements.txt   (one time only)
  python desktop_app.py          -> opens the app window
  python ticket_sorter.py        -> quick demo in the terminal, no window
  python test_ticket_sorter.py   -> automatic tests of the sorting engine
  python test_app.py             -> automatic test of the app window
                                    (the app opens for a few seconds)

Notebook version (step-by-step explanation of every part):
  Open  notebook/Campus_Helpdesk_Ticket_Sorter.ipynb  in Jupyter
  Notebook or Google Colab and choose "Run all".


USING THE APP
-------------
  New Complaint      Type a complaint (or click "Try an Example"), then
                     click "Sort Ticket". The app shows the category, the
                     department, the priority, the queue position, and
                     WHY it decided this.
  Ticket Queue       All open tickets, most urgent first (red = High,
                     yellow = Medium, green = Low). Filter by department,
                     double-click a ticket for details, mark tickets as
                     resolved, or export the queue to a CSV file for Excel.
                     "Reset Demo Data" removes the complaints you typed.
  Model Performance  Accuracy, confusion matrix, and the tickets the
                     system got wrong.
  How It Works       The five steps explained in simple words.


FILES
-----
  Run_Ticket_Sorter.bat     double-click to start the app
  streamlit_app.py          the web version (Streamlit) for hosting online
  .streamlit/config.toml    colours for the web version
  desktop_app.py            the app window (tkinter, comes with Python)
  ticket_sorter.py          the sorting engine (NumPy + Pandas only)
  test_ticket_sorter.py     automatic tests of the sorting engine
  test_app.py               automatic test of the app window
  requirements.txt          the libraries needed: numpy, pandas, streamlit
  data/campus_tickets.csv   the sample dataset: 33 campus complaints
                            (new_tickets.csv and resolved_tickets.csv are
                            created when you use the app)
  notebook/                 the Jupyter notebook version of the project
  report/                   the project report (PDF)
  screenshots/              pictures of the app


HOW IT WORKS (THE MACHINE LEARNING PIPELINE)
--------------------------------------------
  1. Preprocessing      clean the text, fill missing values, remove
                        empty and duplicate tickets            (Pandas)
  2. Feature extraction count each category's keywords, giving a
                        feature matrix X (one row per ticket)  (NumPy)
  3. Classification     highest keyword count wins (np.argmax);
                        no keywords means "Other"              (NumPy)
  4. Priority           base points + 2 per urgent word
                        - 1 per minor word; 3+ = High,
                        1-2 = Medium, 0 or less = Low          (NumPy)
  5. Sorting            High first, then oldest first          (Pandas)
  6. Evaluation         accuracy and confusion matrix          (NumPy + Pandas)


RESULTS
-------
  Sample dataset:  33 tickets -> 30 after cleaning
  Accuracy:        93.3% (28 of 30 correct)
  Mistakes:        T031 (mixed Wi-Fi and portal words) and
                   T032 (spelling mistake "wify")
  New complaints:  all test complaints sorted correctly
  Automatic tests: 45 checks, all pass
                   (26 in test_ticket_sorter.py, 19 in test_app.py)


TOOLS
-----
  Python 3, NumPy and Pandas for all data processing and machine
  learning. tkinter (part of Python) for the window. No other machine
  learning library (such as Scikit-learn or TensorFlow) is used.

AI tools were used to assist in developing this project.
