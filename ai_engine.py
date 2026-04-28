"""
ai_engine.py — job scoring and resume tailoring via Google Gemini API (free tier).

Free tier limits (as of 2025):
  - gemini-1.5-flash: 1,500 requests/day, 1M tokens/min
  - More than enough for daily job hunting.

Setup:
  1. Go to https://aistudio.google.com/app/apikey
  2. Create a free API key (no credit card needed)
  3. Set it in config.py or as env var GEMINI_API_KEY
"""

import json
import logging
import re
import time
import google.generativeai as genai

from profile import PROFILE, MASTER_RESUME

log = logging.getLogger(__name__)

_model = None

def init_gemini(api_key: str):
    global _model
    genai.configure(api_key=api_key)
    _model = genai.GenerativeModel("gemini-1.5-flash")
    log.info("Gemini API initialized.")


def _call(prompt: str, retries=3) -> str:
    for attempt in range(retries):
        try:
            response = _model.generate_content(prompt)
            return response.text
        except Exception as e:
            log.warning(f"Gemini call failed (attempt {attempt+1}): {e}")
            time.sleep(2 ** attempt)
    return ""


def _extract_json(text: str):
    """Strip markdown fences and parse JSON."""
    clean = re.sub(r"```(?:json)?", "", text).replace("```", "").strip()
    # Find first { or [
    start = min(
        (clean.find("{") if "{" in clean else len(clean)),
        (clean.find("[") if "[" in clean else len(clean))
    )
    clean = clean[start:]
    return json.loads(clean)


# ── JOB SCORING ─────────────────────────────────────────────────────────────

SCORE_PROMPT = """You are an expert recruiter and career coach evaluating job fit.

CANDIDATE PROFILE:
Name: {name}
Location: {location}
Target Roles: {targets}
Key Skills: {skills}
Tools: {tools}
Education: {education}
Sectors of Interest: {sectors}

JOB POSTING:
Title: {title}
Company: {company}
Location: {location_job}
Source: {source}
Description:
{description}

Score how well this candidate fits this job on a scale of 0–100.
Consider: title alignment, skill overlap, tool match, location/remote fit, sector fit, seniority match.

Respond ONLY with a JSON object — no markdown, no explanation:
{{
  "score": <integer 0-100>,
  "verdict": "<one of: Strong Match | Good Match | Partial Match | Weak Match>",
  "headline": "<one sentence summary of the fit>",
  "top_reasons": ["<reason 1>", "<reason 2>", "<reason 3>"],
  "gaps": ["<gap 1>", "<gap 2>"],
  "key_requirements": ["<req 1>", "<req 2>", "<req 3>"]
}}"""


def score_job(job: dict) -> dict:
    """Score a job posting against Felipe's profile. Returns enriched job dict."""
    p = PROFILE
    prompt = SCORE_PROMPT.format(
        name=p["name"],
        location=p["location"],
        targets=", ".join(p["target_titles"]),
        skills=", ".join(p["skills"]),
        tools=", ".join(p["tools"]),
        education="; ".join(p["education"]),
        sectors=", ".join(p["sectors"]),
        title=job.get("title", ""),
        company=job.get("company", ""),
        location_job=job.get("location", ""),
        source=job.get("source", ""),
        description=(job.get("description", "") or "")[:1500],
    )

    raw = _call(prompt)
    if not raw:
        return {**job, "score": 0, "verdict": "Unknown", "headline": "Could not score.", "top_reasons": [], "gaps": [], "key_requirements": []}

    try:
        result = _extract_json(raw)
        return {**job, **result}
    except Exception as e:
        log.warning(f"Score parse error for '{job.get('title')}': {e}")
        return {**job, "score": 0, "verdict": "Unknown", "headline": "Parse error.", "top_reasons": [], "gaps": [], "key_requirements": []}


# ── RESUME TAILORING ────────────────────────────────────────────────────────

TAILOR_PROMPT = """You are an expert ATS resume writer and career coach specializing in Learning & Development roles in Canada.

TASK: Tailor the candidate's master resume for this specific job posting. The output must be ATS-optimized, use keywords from the job description naturally, and read as confident human-authored professional prose.

MASTER RESUME:
{master_resume}

TARGET JOB:
Title: {title}
Company: {company}
Location: {location}
Description:
{description}

RULES:
1. 2-page maximum. Keep all factual content — do not invent experience.
2. Reorder and emphasize bullet points to match the job's priority requirements.
3. Inject relevant keywords from the job description into existing bullets naturally.
4. Tailor the Professional Summary to speak directly to this role and company.
5. Do NOT use em dashes as sentence connectors. Do NOT use " - " as a connector.
6. Do NOT use AI-pattern openers: "Moreover," "Furthermore," "It is worth noting."
7. Font/formatting: Arial, navy accent #1F3864. No tables, columns, or graphics (ATS-safe).
8. Keep contact info exactly as provided.
9. Write in formal, professional, natural prose. No buzzword stuffing.

CONTACT INFO TO USE:
{name} | {location} | {email} | {phone}
LinkedIn: {linkedin} | Portfolio: {portfolio}

Respond with the full tailored resume text, formatted with clear section headers.
Label any estimated metrics as "[approx.]" in the resume text itself. Do not flag them in a note.
"""

def tailor_resume(job: dict) -> str:
    """Generate an ATS-tailored resume for a specific job. Returns resume text."""
    p = PROFILE
    prompt = TAILOR_PROMPT.format(
        master_resume=MASTER_RESUME,
        title=job.get("title", ""),
        company=job.get("company", ""),
        location=job.get("location", ""),
        description=(job.get("description", "") or "")[:2000],
        name=p["name"],
        location=p["location"],
        email=p["email"],
        phone=p["phone"],
        linkedin=p["linkedin"],
        portfolio=p["portfolio"],
    )

    raw = _call(prompt)
    return raw.strip() if raw else "Resume generation failed."


# ── COVER LETTER ─────────────────────────────────────────────────────────────

COVER_PROMPT = """You are an expert cover letter writer for Learning & Development professionals in Canada.

Write a tailored, confident cover letter for the job below. It must read as human-authored — not AI-generated.

CANDIDATE: {name}, based in {location}.
ROLE: {title} at {company}
JOB DESCRIPTION:
{description}

CANDIDATE BACKGROUND SUMMARY:
{summary}

RULES:
- 3 paragraphs max. Under 350 words.
- Open with a specific, compelling hook — not "I am writing to apply for..."
- Demonstrate understanding of the company/role.
- Connect the candidate's specific experience to their top 2-3 requirements.
- Close with a confident, action-oriented call to action.
- Do NOT use em dashes as sentence connectors.
- Do NOT use AI phrases: "Moreover," "Furthermore," "It is worth noting," "Passionate about."
- Include portfolio link: {portfolio}
- Professional, warm, direct tone.
"""

def generate_cover_letter(job: dict) -> str:
    p = PROFILE
    prompt = COVER_PROMPT.format(
        name=p["name"],
        location=p["location"],
        title=job.get("title", ""),
        company=job.get("company", ""),
        description=(job.get("description", "") or "")[:1500],
        summary=MASTER_RESUME[:800],
        portfolio=p["portfolio"],
    )
    raw = _call(prompt)
    return raw.strip() if raw else "Cover letter generation failed."
