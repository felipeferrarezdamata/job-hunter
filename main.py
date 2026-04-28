"""
main.py — Job Hunter entry point.

Usage:
  python main.py               # Run once now
  python main.py --schedule    # Run once now, then daily at the time in config.py
  python main.py --resume      # Score jobs AND generate tailored resumes
  python main.py --covers      # Score jobs AND generate cover letters
  python main.py --all         # Everything: score + resume + cover letter
  python main.py --no-browser  # Don't auto-open report in browser
"""

import argparse
import json
import logging
import os
import sys
import webbrowser
from datetime import datetime
from pathlib import Path

import schedule
import time as time_module

import config
from fetchers import fetch_all_jobs
from ai_engine import init_gemini, score_job, tailor_resume, generate_cover_letter
from report import generate_report

# ── LOGGING ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL, "INFO"),
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


# ── CACHE ────────────────────────────────────────────────────────────────────

def load_cache() -> dict:
    path = Path(config.OUTPUT_DIR) / config.JOBS_CACHE_FILENAME
    if path.exists():
        try:
            return json.loads(path.read_text())
        except Exception:
            pass
    return {}


def save_cache(cache: dict):
    path = Path(config.OUTPUT_DIR) / config.JOBS_CACHE_FILENAME
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cache, indent=2, ensure_ascii=False))


# ── CORE RUN ─────────────────────────────────────────────────────────────────

def run(gen_resumes: bool = False, gen_covers: bool = False, open_browser: bool = True):
    print("\n" + "═" * 60)
    print(f"  JOB HUNTER — {datetime.now().strftime('%B %d, %Y %H:%M')}")
    print("═" * 60)

    # Validate API key
    if config.GEMINI_API_KEY == "PASTE_YOUR_KEY_HERE":
        print("\n❌ ERROR: No Gemini API key set.")
        print("   1. Go to https://aistudio.google.com/app/apikey")
        print("   2. Create a free key")
        print("   3. Open config.py and paste it where it says PASTE_YOUR_KEY_HERE")
        sys.exit(1)

    init_gemini(config.GEMINI_API_KEY)

    # ── 1. FETCH ──────────────────────────────────────────────────────────────
    print("\n🔍  Fetching jobs from Canadian job boards...")
    jobs = fetch_all_jobs()
    print(f"    Found {len(jobs)} total postings.")

    if not jobs:
        print("    No jobs fetched. Check your internet connection.")
        return

    # ── 2. SCORE ──────────────────────────────────────────────────────────────
    print(f"\n🤖  Scoring jobs against your profile (threshold: {config.MIN_MATCH_SCORE}%)...")
    cache = load_cache()
    scored = []

    for i, job in enumerate(jobs, 1):
        jid = job["id"]

        # Use cached score if available (avoids burning API quota on re-runs)
        if jid in cache and "score" in cache[jid]:
            scored_job = {**job, **{k: cache[jid][k] for k in
                ["score", "verdict", "headline", "top_reasons", "gaps", "key_requirements"]
                if k in cache[jid]}}
            scored.append(scored_job)
            print(f"    [{i:02d}/{len(jobs)}] (cached) {job['title']} — {scored_job['score']}")
            continue

        result = score_job(job)
        scored.append(result)

        # Cache the score
        cache[jid] = {
            "score": result.get("score", 0),
            "verdict": result.get("verdict", ""),
            "headline": result.get("headline", ""),
            "top_reasons": result.get("top_reasons", []),
            "gaps": result.get("gaps", []),
            "key_requirements": result.get("key_requirements", []),
        }

        emoji = "🟢" if result["score"] >= 80 else "🟡" if result["score"] >= 60 else "⚫"
        print(f"    [{i:02d}/{len(jobs)}] {emoji} {result['score']:3d}  {job['title']} @ {job['company']}")
        time_module.sleep(0.3)  # Rate limit courtesy pause

    save_cache(cache)

    # Filter to threshold
    matched = [j for j in scored if j.get("score", 0) >= config.MIN_MATCH_SCORE]
    matched.sort(key=lambda j: j.get("score", 0), reverse=True)
    print(f"\n    ✅ {len(matched)} jobs at {config.MIN_MATCH_SCORE}%+ match")

    # ── 3. TAILOR RESUMES ─────────────────────────────────────────────────────
    if gen_resumes and matched:
        print(f"\n📄  Generating tailored resumes for top {min(len(matched),5)} matches...")
        for job in matched[:5]:
            if "tailored_resume" not in cache.get(job["id"], {}):
                print(f"    Writing resume for: {job['title']} @ {job['company']}")
                resume_text = tailor_resume(job)
                job["tailored_resume"] = resume_text
                cache[job["id"]]["tailored_resume"] = resume_text
                time_module.sleep(0.5)
            else:
                job["tailored_resume"] = cache[job["id"]]["tailored_resume"]
        save_cache(cache)

    # ── 4. COVER LETTERS ──────────────────────────────────────────────────────
    if gen_covers and matched:
        print(f"\n✉️   Generating cover letters for top {min(len(matched),5)} matches...")
        for job in matched[:5]:
            if "cover_letter" not in cache.get(job["id"], {}):
                print(f"    Writing cover letter for: {job['title']} @ {job['company']}")
                cover_text = generate_cover_letter(job)
                job["cover_letter"] = cover_text
                cache[job["id"]]["cover_letter"] = cover_text
                time_module.sleep(0.5)
            else:
                job["cover_letter"] = cache[job["id"]]["cover_letter"]
        save_cache(cache)

    # ── 5. REPORT ─────────────────────────────────────────────────────────────
    print("\n📊  Generating dashboard report...")
    report_path = str(Path(config.OUTPUT_DIR) / config.REPORT_FILENAME)
    generate_report(scored, output_path=report_path, min_score=config.MIN_MATCH_SCORE)

    if open_browser and config.AUTO_OPEN_BROWSER:
        abs_path = Path(report_path).resolve()
        webbrowser.open(f"file://{abs_path}")
        print(f"    Opened in browser: {abs_path}")

    print("\n" + "═" * 60)
    print(f"  Done. {len(matched)} matches found.")
    print("═" * 60 + "\n")


# ── SCHEDULER ────────────────────────────────────────────────────────────────

def run_scheduled(gen_resumes, gen_covers, open_browser):
    """Run once immediately, then daily at the configured time."""
    run(gen_resumes=gen_resumes, gen_covers=gen_covers, open_browser=open_browser)

    schedule.every().day.at(config.DAILY_RUN_TIME).do(
        run, gen_resumes=gen_resumes, gen_covers=gen_covers, open_browser=open_browser
    )
    print(f"⏰  Scheduled to run daily at {config.DAILY_RUN_TIME}. Press Ctrl+C to stop.\n")

    while True:
        schedule.run_pending()
        time_module.sleep(30)


# ── CLI ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Job Hunter — AI-powered job matching for Felipe")
    parser.add_argument("--schedule", action="store_true", help="Run now and then daily")
    parser.add_argument("--resume", action="store_true", help="Generate tailored resumes")
    parser.add_argument("--covers", action="store_true", help="Generate cover letters")
    parser.add_argument("--all", dest="all_docs", action="store_true", help="Resume + cover letter")
    parser.add_argument("--no-browser", action="store_true", help="Don't open browser")
    args = parser.parse_args()

    gen_resumes = args.resume or args.all_docs or config.GENERATE_RESUMES
    gen_covers  = args.covers or args.all_docs or config.GENERATE_COVERS
    open_browser = not args.no_browser

    if args.schedule:
        run_scheduled(gen_resumes, gen_covers, open_browser)
    else:
        run(gen_resumes=gen_resumes, gen_covers=gen_covers, open_browser=open_browser)
