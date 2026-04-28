"""
config.py — all settings for the job hunter app.

FIRST-TIME SETUP:
  1. Get your free Gemini API key at: https://aistudio.google.com/app/apikey
     (No credit card. 1,500 free requests/day.)
  2. Paste your key below where it says AIzaSyBz8uFcrhfTevaSUg7d_A1H1-3Lrll4qbk
  3. That's it. Run: python main.py
"""

import os

# ── GEMINI API KEY ────────────────────────────────────────────────────────────
# Option A: paste directly here (simpler)
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "PASTE_YOUR_KEY_HERE")

# Option B: set as environment variable instead:
#   Mac/Linux:  export GEMINI_API_KEY="your_key_here"
#   Windows:    set GEMINI_API_KEY=your_key_here

# ── JOB MATCH SETTINGS ───────────────────────────────────────────────────────
MIN_MATCH_SCORE = 60        # Only show jobs scoring 60% or higher
GENERATE_RESUMES = True     # Set False to skip resume tailoring (faster runs)
GENERATE_COVERS = False     # Set True to also generate cover letters each run

# ── OUTPUT ────────────────────────────────────────────────────────────────────
OUTPUT_DIR = "output"
REPORT_FILENAME = "report.html"
JOBS_CACHE_FILENAME = "jobs_cache.json"  # Saves raw job data between runs

# ── SCHEDULE ─────────────────────────────────────────────────────────────────
# The app runs automatically at this time daily when you use: python main.py --schedule
DAILY_RUN_TIME = "08:00"    # 24h format, your local time

# ── OPEN BROWSER ─────────────────────────────────────────────────────────────
AUTO_OPEN_BROWSER = True    # Automatically open the report after each run

# ── LOGGING ──────────────────────────────────────────────────────────────────
LOG_LEVEL = "INFO"          # DEBUG for verbose output
