# Job Hunter 🎯
**AI-powered daily job matching for L&D roles in Canada — runs free, no Claude credits used.**

---

## What It Does
- Crawls **JobBank, LinkedIn, RemoteOK, and WorkBC** daily for L&D / Instructional Design roles
- Scores each posting against your profile using **Google Gemini AI** (free tier)
- Shows only jobs at **60%+ match** in a visual HTML dashboard
- Generates **ATS-optimized tailored resumes** for your top matches
- Optionally generates **cover letters** per role
- Caches results so repeat runs don't waste API quota

---

## Setup (5 minutes, one-time)

### 1. Install Python
Download from https://python.org (3.10 or higher)

### 2. Get Your Free Gemini API Key
1. Go to https://aistudio.google.com/app/apikey
2. Sign in with your Google account
3. Click **Create API Key**
4. Copy the key

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Add Your API Key
Open `config.py` and replace `PASTE_YOUR_KEY_HERE` with your key:
```python
GEMINI_API_KEY = "AIza..."
```

### 5. Run It
```bash
python main.py
```
The report opens automatically in your browser.

---

## Usage

| Command | What it does |
|---|---|
| `python main.py` | Fetch, score, open report |
| `python main.py --resume` | + tailored resume for top 5 matches |
| `python main.py --covers` | + cover letter for top 5 matches |
| `python main.py --all` | + both resume and cover letter |
| `python main.py --schedule` | Run now, then every day at 8 AM |
| `python main.py --no-browser` | Don't auto-open browser |

---

## Customization

| File | What to edit |
|---|---|
| `config.py` | API key, match threshold, schedule time |
| `profile.py` | Your skills, tools, target roles, master resume text |
| `fetchers.py` | Add/remove job board sources |

### Changing the match threshold
In `config.py`:
```python
MIN_MATCH_SCORE = 60  # change to 70 for stricter filtering
```

### Adding more job sources
Open `fetchers.py` and add a new fetcher function following the same pattern as the existing ones.

---

## Cost
**$0.** Google Gemini free tier allows 1,500 requests/day.
A full daily run (fetch + score + 5 resumes) uses ~50–80 requests.

---

## File Structure
```
job-hunter/
├── main.py          ← Run this
├── config.py        ← Your settings & API key
├── profile.py       ← Your background & master resume
├── fetchers.py      ← Job board scrapers
├── ai_engine.py     ← Gemini AI: scoring + resume tailoring
├── report.py        ← HTML dashboard generator
├── requirements.txt
└── output/
    ├── report.html       ← Opens in browser after each run
    └── jobs_cache.json   ← Cached scores (avoids re-scoring)
```
