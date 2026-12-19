PROJECTPILOT - LOCAL FLASK WEBSITE
==================================

CONTENTS
--------
app.py                  Complete Flask application. HTML and CSS are embedded.
requirements.txt        Python package list.
RUN_PROJECTPILOT.bat    Windows start script.

FEATURES INCLUDED
-----------------
- Student signup, login, logout and profile
- Dashboard
- Department, semester and subject-wise study-resource pages
- Semester roadmap
- Subject-selected tutor and quizzes
- Internship and hackathon listing pages with profile matching estimates
- Project idea library
- Profile-based project matching
- Project entry, saved projects and project score analysis
- Score breakdown, suggested improvements and interview questions
- IT industry learning page
- SQLite database created automatically in this folder

RUN ON WINDOWS
--------------
1. Extract this folder somewhere convenient, for example Downloads.
2. Open the extracted ProjectPilot_Complete folder in VS Code.
3. Double-click RUN_PROJECTPILOT.bat, OR open the VS Code terminal in this folder
   and run:

       py -m venv .venv
       .venv\Scripts\python.exe -m pip install -r requirements.txt
       .venv\Scripts\python.exe app.py

4. Keep the terminal window open.
5. Open this address in Chrome:

       http://127.0.0.1:5000

6. Choose Sign up, create an account, and complete your profile.

IMPORTANT NOTES
---------------
- Do not open app.py by double-clicking it. Start the server using the steps above.
- The database file projectpilot.db is created automatically beside app.py.
- This is a local student project/demo, not a production authentication service.
- Some study-resource entries are structured starter notes; confirm academic
  content against your university syllabus and prescribed materials.
- Internship and hackathon entries are example directory records. Always open
  the official source and verify current eligibility, deadlines, fees and venue.
- This package creates its own database. It does not overwrite the database in
  your older ProjectPilot folder.
