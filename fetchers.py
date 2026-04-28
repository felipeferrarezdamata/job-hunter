"""
fetchers.py — pulls jobs from free Canadian job sources (no scraping, no API keys).

Sources:
  1. JobBank.gc.ca   — Government of Canada public job search API
  2. LinkedIn        — Public RSS / URL-based job feed
  3. RemoteOK        — Open JSON API (remote roles)
  4. WorkBC          — BC-specific job board RSS
"""

import requests
import feedparser
import hashlib
import json
import time
import logging
from datetime import datetime

log = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; JobHunterBot/1.0; +personal-use)"
}

# ── HELPERS ─────────────────────────────────────────────────────────────────

def _job_id(title, company, url=""):
    key = f"{title}{company}{url}".lower().strip()
    return hashlib.md5(key.encode()).hexdigest()[:12]


def _safe_get(url, timeout=10, **kwargs):
    try:
        r = requests.get(url, headers=HEADERS, timeout=timeout, **kwargs)
        r.raise_for_status()
        return r
    except Exception as e:
        log.warning(f"Fetch failed [{url}]: {e}")
        return None


# ── 1. JOBBANK (Government of Canada) ───────────────────────────────────────

JOBBANK_SEARCH = "https://www.jobbank.gc.ca/jobsearch/jobsearch?searchstring={query}&locationstring={location}&sort=D&action=search&nid=11"

JOBBANK_QUERIES = [
    ("learning development", "British+Columbia"),
    ("instructional designer", "British+Columbia"),
    ("training specialist", "British+Columbia"),
    ("L&D coordinator", "British+Columbia"),
    ("learning designer", "Vancouver"),
]

def fetch_jobbank():
    """Fetch from JobBank RSS feeds."""
    jobs = []
    base_rss = "https://www.jobbank.gc.ca/jobsearch/rss?searchstring={query}&locationstring={location}&sort=D"

    for query, location in JOBBANK_QUERIES:
        url = base_rss.format(
            query=requests.utils.quote(query),
            location=location
        )
        feed = feedparser.parse(url)
        for entry in feed.entries[:6]:
            title = entry.get("title", "").strip()
            # JobBank title format: "Job Title - Company - Location"
            parts = [p.strip() for p in title.split(" - ")]
            job_title = parts[0] if parts else title
            company = parts[1] if len(parts) > 1 else "Unknown"
            loc = parts[2] if len(parts) > 2 else location

            description = entry.get("summary", "") or entry.get("description", "")
            link = entry.get("link", "")
            published = entry.get("published", "")

            jobs.append({
                "id": _job_id(job_title, company, link),
                "title": job_title,
                "company": company,
                "location": loc,
                "url": link,
                "description": description,
                "date_posted": published,
                "source": "JobBank",
            })
        time.sleep(0.5)

    log.info(f"JobBank: fetched {len(jobs)} jobs")
    return jobs


# ── 2. LINKEDIN (public RSS-style URL) ──────────────────────────────────────

LINKEDIN_QUERIES = [
    "learning+and+development+specialist",
    "instructional+designer",
    "training+coordinator",
    "learning+designer",
]

def fetch_linkedin():
    """
    LinkedIn doesn't offer a public API, but their job search pages can be
    queried with specific parameters and parsed. We use the public-facing
    search URL and parse what's available.

    Note: LinkedIn aggressively blocks bots. This fetcher uses the RSS-style
    approach and falls back gracefully if blocked.
    """
    jobs = []
    base = (
        "https://www.linkedin.com/jobs/search?keywords={query}"
        "&location=British+Columbia%2C+Canada&f_TPR=r86400&position=1&pageNum=0"
    )

    for query in LINKEDIN_QUERIES:
        url = base.format(query=query)
        r = _safe_get(url, timeout=12)
        if not r:
            continue

        # LinkedIn returns HTML — we do basic extraction without BeautifulSoup
        html = r.text
        # Extract job titles from JSON-LD if present
        if '"jobTitle"' in html:
            import re
            titles = re.findall(r'"jobTitle"\s*:\s*"([^"]+)"', html)
            companies = re.findall(r'"hiringOrganization".*?"name"\s*:\s*"([^"]+)"', html)
            urls = re.findall(r'"url"\s*:\s*"(https://www\.linkedin\.com/jobs/view/[^"]+)"', html)

            for i, title in enumerate(titles[:5]):
                company = companies[i] if i < len(companies) else "Unknown"
                job_url = urls[i] if i < len(urls) else url
                jobs.append({
                    "id": _job_id(title, company, job_url),
                    "title": title,
                    "company": company,
                    "location": "British Columbia, Canada",
                    "url": job_url,
                    "description": f"See full description at {job_url}",
                    "date_posted": datetime.now().strftime("%Y-%m-%d"),
                    "source": "LinkedIn",
                })
        time.sleep(1)

    log.info(f"LinkedIn: fetched {len(jobs)} jobs")
    return jobs


# ── 3. REMOTEOK (open JSON API) ─────────────────────────────────────────────

REMOTEOK_TAGS = ["learning", "training", "instructional-design", "education", "hr"]

def fetch_remoteok():
    """RemoteOK has a fully open JSON API — no key needed."""
    jobs = []
    r = _safe_get("https://remoteok.com/api", timeout=15)
    if not r:
        return jobs

    try:
        data = r.json()
    except Exception:
        return jobs

    # First item is a legal notice dict, skip it
    postings = [d for d in data if isinstance(d, dict) and d.get("position")]

    for post in postings:
        tags = [t.lower() for t in post.get("tags", [])]
        if not any(t in tags for t in REMOTEOK_TAGS):
            continue

        title = post.get("position", "")
        company = post.get("company", "Unknown")
        jobs.append({
            "id": _job_id(title, company, post.get("url", "")),
            "title": title,
            "company": company,
            "location": "Remote",
            "url": post.get("url", "https://remoteok.com"),
            "description": post.get("description", ""),
            "date_posted": post.get("date", ""),
            "source": "RemoteOK",
        })

    log.info(f"RemoteOK: fetched {len(jobs)} jobs")
    return jobs[:15]


# ── 4. WORKBC ────────────────────────────────────────────────────────────────

WORKBC_QUERIES = [
    "learning+development",
    "instructional+designer",
    "training+coordinator",
]

def fetch_workbc():
    """WorkBC — BC government job board, RSS-based."""
    jobs = []
    base = "https://www.workbc.ca/Jobs-Careers/Find-Jobs.aspx?rss=1&searchterm={query}&region=all"

    for query in WORKBC_QUERIES:
        url = base.format(query=query)
        feed = feedparser.parse(url)
        for entry in feed.entries[:5]:
            title = entry.get("title", "").strip()
            description = entry.get("summary", "")
            link = entry.get("link", "")
            published = entry.get("published", "")

            # Extract company from description if possible
            company = "BC Employer"
            import re
            m = re.search(r'Employer:\s*([^\n<]+)', description)
            if m:
                company = m.group(1).strip()

            jobs.append({
                "id": _job_id(title, company, link),
                "title": title,
                "company": company,
                "location": "British Columbia, Canada",
                "url": link,
                "description": description,
                "date_posted": published,
                "source": "WorkBC",
            })
        time.sleep(0.5)

    log.info(f"WorkBC: fetched {len(jobs)} jobs")
    return jobs


# ── MASTER FETCH ─────────────────────────────────────────────────────────────

def fetch_all_jobs():
    """Run all fetchers and deduplicate by job ID."""
    all_jobs = []
    fetchers = [
        ("JobBank", fetch_jobbank),
        ("LinkedIn", fetch_linkedin),
        ("RemoteOK", fetch_remoteok),
        ("WorkBC", fetch_workbc),
    ]

    for name, fn in fetchers:
        try:
            results = fn()
            all_jobs.extend(results)
            log.info(f"{name}: {len(results)} jobs fetched")
        except Exception as e:
            log.error(f"{name} fetcher failed: {e}")

    # Deduplicate
    seen = set()
    unique = []
    for job in all_jobs:
        if job["id"] not in seen:
            seen.add(job["id"])
            unique.append(job)

    log.info(f"Total unique jobs fetched: {len(unique)}")
    return unique
