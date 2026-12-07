# CertiFlow — ELEC4 CS-20
Seminar Certificate Generator and Mail-Merge Automation

Phase 1 starter only. Not a completed submission.

## Team
- Kristine Mae Peralta
- Mica Danielle Soriano
- Maricris Panuyas

## Local setup (Windows PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m pipeline.run
.\.venv\Scripts\python.exe app.py
```
Open http://127.0.0.1:5000/.

## Implemented
Flask starter screen, health endpoint, raw CSV acquisition, fictional sample CSV and starter tests.

## Pending
AI-slop baseline, database, authentication, role authorization, full pipeline, PDF generation, verification, external APIs, email, CRUD API, final UI, architecture and compare pages, complete tests, deployment and the professor's 17-section README.

No real participant data is included. The starter was generated with ChatGPT assistance; members should review, implement and test their own contributions.
