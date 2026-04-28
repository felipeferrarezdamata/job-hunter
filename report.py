"""
report.py — generates a polished HTML dashboard from scored job results.
Opens automatically in your default browser after each run.
"""

import json
from datetime import datetime
from pathlib import Path


SCORE_COLOR = lambda s: "#22c55e" if s >= 80 else "#f59e0b" if s >= 60 else "#6b7280"
VERDICT_STYLE = {
    "Strong Match": ("rgba(34,197,94,0.15)", "#22c55e"),
    "Good Match":   ("rgba(245,158,11,0.15)", "#f59e0b"),
    "Partial Match":("rgba(59,130,246,0.12)", "#60a5fa"),
    "Weak Match":   ("rgba(107,114,128,0.12)", "#6b7280"),
}


def _score_ring_svg(score: int) -> str:
    color = SCORE_COLOR(score)
    r, stroke = 26, 6
    circ = 2 * 3.14159 * r
    dash = (score / 100) * circ
    return f"""
    <svg width="68" height="68" viewBox="0 0 68 68">
      <circle cx="34" cy="34" r="{r}" fill="none" stroke="#1e293b" stroke-width="{stroke}"/>
      <circle cx="34" cy="34" r="{r}" fill="none" stroke="{color}" stroke-width="{stroke}"
        stroke-dasharray="{dash:.1f} {circ:.1f}" stroke-linecap="round"
        transform="rotate(-90 34 34)"/>
      <text x="34" y="39" text-anchor="middle" fill="{color}"
        font-size="13" font-weight="700" font-family="'DM Mono',monospace">{score}</text>
    </svg>"""


def _job_card(job: dict, index: int) -> str:
    score = job.get("score", 0)
    verdict = job.get("verdict", "Unknown")
    bg, border = VERDICT_STYLE.get(verdict, ("rgba(107,114,128,0.1)", "#6b7280"))
    color = SCORE_COLOR(score)

    reasons_html = "".join(
        f'<li>{r}</li>' for r in (job.get("top_reasons") or [])
    )
    gaps_html = "".join(
        f'<li>{g}</li>' for g in (job.get("gaps") or [])
    )
    reqs_html = "".join(
        f'<span class="tag">{r}</span>' for r in (job.get("key_requirements") or [])
    )
    source_colors = {
        "JobBank": "#3b82f6", "LinkedIn": "#0a66c2",
        "RemoteOK": "#10b981", "WorkBC": "#8b5cf6"
    }
    src_color = source_colors.get(job.get("source", ""), "#6b7280")

    apply_btn = f'<a href="{job["url"]}" target="_blank" class="apply-btn">Apply Now →</a>' if job.get("url") else ""

    has_resume = bool(job.get("tailored_resume"))
    has_cover = bool(job.get("cover_letter"))

    resume_section = f"""
    <div class="expandable">
      <button class="expand-btn" onclick="toggle('resume-{index}', this)">📄 View Tailored Resume</button>
      <div id="resume-{index}" class="expand-content">
        <pre>{job.get('tailored_resume','')}</pre>
      </div>
    </div>""" if has_resume else ""

    cover_section = f"""
    <div class="expandable">
      <button class="expand-btn" onclick="toggle('cover-{index}', this)">✉️ View Cover Letter</button>
      <div id="cover-{index}" class="expand-content">
        <pre>{job.get('cover_letter','')}</pre>
      </div>
    </div>""" if has_cover else ""

    return f"""
    <div class="card" style="border-color:{border}; animation-delay:{index*0.06}s">
      <div class="card-header">
        <div class="ring">{_score_ring_svg(score)}</div>
        <div class="card-meta">
          <div class="card-title-row">
            <span class="job-title">{job.get('title','')}</span>
            <span class="verdict-badge" style="background:{bg};color:{color};border-color:{color}">{verdict}</span>
            <span class="source-tag" style="color:{src_color};border-color:{src_color}">{job.get('source','')}</span>
          </div>
          <div class="company-line">{job.get('company','')} &nbsp;·&nbsp; {job.get('location','')}</div>
          <div class="headline">{job.get('headline','')}</div>
          {f'<div class="tags-row">{reqs_html}</div>' if reqs_html else ''}
        </div>
      </div>

      <div class="card-body">
        <div class="two-col">
          <div>
            <div class="col-label" style="color:#22c55e">✓ Why It Fits</div>
            <ul class="reason-list">{reasons_html}</ul>
          </div>
          <div>
            <div class="col-label" style="color:#f59e0b">⚠ Gaps to Address</div>
            <ul class="gap-list">{gaps_html}</ul>
          </div>
        </div>
      </div>

      <div class="card-footer">
        {apply_btn}
        {resume_section}
        {cover_section}
      </div>
    </div>"""


def generate_report(jobs: list, output_path: str = "output/report.html", min_score: int = 60):
    matched = [j for j in jobs if j.get("score", 0) >= min_score]
    matched.sort(key=lambda j: j.get("score", 0), reverse=True)

    now = datetime.now().strftime("%B %d, %Y at %H:%M")
    total = len(jobs)
    above = len(matched)
    avg = round(sum(j.get("score",0) for j in jobs) / total, 1) if total else 0

    source_counts = {}
    for j in jobs:
        s = j.get("source", "Other")
        source_counts[s] = source_counts.get(s, 0) + 1
    source_pills = " ".join(
        f'<span class="src-pill">{s}: {c}</span>' for s, c in source_counts.items()
    )

    cards_html = "\n".join(_job_card(j, i) for i, j in enumerate(matched))
    if not cards_html:
        cards_html = '<div class="empty">No jobs above the match threshold were found today. Try again tomorrow!</div>'

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Job Hunt Dashboard — {now}</title>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=DM+Mono:wght@400;500&family=Playfair+Display:wght@700&display=swap" rel="stylesheet">
<style>
  :root {{
    --bg: #060d1a;
    --surface: #0d1a2e;
    --border: #1e3a5f;
    --text: #e2e8f0;
    --muted: #94a3b8;
    --navy: #1F3864;
    --accent: #3b82f6;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    background: var(--bg);
    color: var(--text);
    font-family: 'DM Sans', sans-serif;
    min-height: 100vh;
    background-image:
      radial-gradient(ellipse 80% 50% at 50% -10%, rgba(30,58,160,0.25) 0%, transparent 70%);
  }}

  /* ── HEADER ── */
  header {{
    border-bottom: 1px solid var(--border);
    padding: 32px 40px 24px;
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    flex-wrap: wrap;
    gap: 16px;
  }}
  .brand {{ font-family: 'Playfair Display', serif; font-size: 26px; color: #fff; }}
  .brand span {{ color: var(--accent); }}
  .run-time {{ font-family: 'DM Mono', monospace; font-size: 12px; color: var(--muted); }}

  /* ── STATS BAR ── */
  .stats-bar {{
    display: flex; gap: 24px; padding: 24px 40px;
    border-bottom: 1px solid var(--border);
    flex-wrap: wrap;
  }}
  .stat {{
    display: flex; flex-direction: column; gap: 2px;
  }}
  .stat-value {{
    font-family: 'DM Mono', monospace;
    font-size: 28px; font-weight: 500; color: var(--accent);
  }}
  .stat-label {{ font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.08em; }}
  .source-row {{ display: flex; gap: 8px; align-items: center; flex-wrap: wrap; padding: 16px 40px; border-bottom: 1px solid var(--border); }}
  .src-pill {{
    font-family: 'DM Mono', monospace; font-size: 11px;
    padding: 3px 10px; border-radius: 20px;
    background: rgba(59,130,246,0.1); border: 1px solid rgba(59,130,246,0.3);
    color: var(--accent);
  }}

  /* ── CARDS ── */
  main {{ padding: 32px 40px; max-width: 1100px; margin: 0 auto; }}
  .section-title {{
    font-family: 'Playfair Display', serif;
    font-size: 18px; color: var(--muted);
    margin-bottom: 24px; padding-bottom: 12px;
    border-bottom: 1px solid var(--border);
  }}
  .card {{
    background: linear-gradient(135deg, #0a1628 0%, #0f2040 100%);
    border: 1px solid var(--border);
    border-radius: 14px;
    margin-bottom: 20px;
    overflow: hidden;
    animation: fadeUp 0.5s ease both;
    transition: transform 0.2s, box-shadow 0.2s;
  }}
  .card:hover {{
    transform: translateY(-2px);
    box-shadow: 0 12px 40px rgba(0,0,0,0.4);
  }}
  @keyframes fadeUp {{
    from {{ opacity: 0; transform: translateY(16px); }}
    to   {{ opacity: 1; transform: translateY(0); }}
  }}

  .card-header {{
    display: flex; gap: 20px; padding: 22px 24px 16px;
  }}
  .ring {{ flex-shrink: 0; }}
  .card-meta {{ flex: 1; min-width: 0; }}
  .card-title-row {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 6px; }}
  .job-title {{ font-size: 16px; font-weight: 700; color: #f1f5f9; }}
  .verdict-badge {{
    font-family: 'DM Mono', monospace; font-size: 10px; font-weight: 600;
    padding: 2px 9px; border-radius: 4px; border: 1px solid;
    text-transform: uppercase; letter-spacing: 0.06em;
  }}
  .source-tag {{
    font-family: 'DM Mono', monospace; font-size: 10px;
    padding: 2px 8px; border-radius: 4px; border: 1px solid;
    opacity: 0.8;
  }}
  .company-line {{ font-family: 'DM Mono', monospace; font-size: 12px; color: var(--muted); margin-bottom: 8px; }}
  .headline {{ font-size: 13px; color: #cbd5e1; line-height: 1.55; margin-bottom: 10px; }}
  .tags-row {{ display: flex; gap: 6px; flex-wrap: wrap; }}
  .tag {{
    font-size: 11px; padding: 2px 8px; border-radius: 4px;
    background: rgba(59,130,246,0.1); border: 1px solid rgba(59,130,246,0.2);
    color: #93c5fd;
  }}

  .card-body {{
    padding: 0 24px 16px;
    border-top: 1px solid rgba(255,255,255,0.04);
  }}
  .two-col {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; padding-top: 16px; }}
  .col-label {{ font-family: 'DM Mono', monospace; font-size: 10px; font-weight: 600; letter-spacing: 0.1em; text-transform: uppercase; margin-bottom: 8px; }}
  .reason-list, .gap-list {{ padding-left: 16px; }}
  .reason-list li, .gap-list li {{ font-size: 12px; color: var(--muted); margin-bottom: 4px; line-height: 1.5; }}

  .card-footer {{
    padding: 14px 24px;
    border-top: 1px solid rgba(255,255,255,0.04);
    display: flex; gap: 12px; flex-wrap: wrap; align-items: center;
  }}
  .apply-btn {{
    background: #1d4ed8; color: #fff; border: none; border-radius: 7px;
    padding: 8px 18px; font-size: 13px; font-weight: 600;
    text-decoration: none; font-family: 'DM Sans', sans-serif;
    transition: background 0.2s;
  }}
  .apply-btn:hover {{ background: #2563eb; }}

  /* ── EXPANDABLE ── */
  .expandable {{ display: inline-block; }}
  .expand-btn {{
    background: transparent; color: #60a5fa;
    border: 1px solid var(--border); border-radius: 7px;
    padding: 7px 14px; font-size: 12px; cursor: pointer;
    font-family: 'DM Sans', sans-serif; transition: border-color 0.2s;
  }}
  .expand-btn:hover {{ border-color: #60a5fa; }}
  .expand-content {{
    display: none; margin-top: 14px;
    background: #060d1a; border: 1px solid var(--border); border-radius: 8px;
    padding: 20px; max-height: 520px; overflow-y: auto;
  }}
  .expand-content pre {{
    font-family: 'DM Mono', monospace; font-size: 12px;
    color: #cbd5e1; white-space: pre-wrap; line-height: 1.7;
  }}
  .empty {{ color: var(--muted); font-style: italic; text-align: center; padding: 60px 0; }}

  @media (max-width: 640px) {{
    header, .stats-bar, .source-row, main {{ padding-left: 20px; padding-right: 20px; }}
    .two-col {{ grid-template-columns: 1fr; }}
  }}
</style>
</head>
<body>

<header>
  <div>
    <div class="brand">Job<span>Hunt</span> Dashboard</div>
    <div class="run-time">Felipe Ferrarez da Mata &nbsp;·&nbsp; Last run: {now}</div>
  </div>
</header>

<div class="stats-bar">
  <div class="stat"><span class="stat-value">{above}</span><span class="stat-label">Matches (60%+)</span></div>
  <div class="stat"><span class="stat-value">{total}</span><span class="stat-label">Jobs Scanned</span></div>
  <div class="stat"><span class="stat-value">{avg}</span><span class="stat-label">Avg Score</span></div>
  <div class="stat"><span class="stat-value">{min_score}%</span><span class="stat-label">Threshold</span></div>
</div>

<div class="source-row">
  <span style="font-size:12px;color:var(--muted);margin-right:4px;">Sources:</span>
  {source_pills}
</div>

<main>
  <div class="section-title">Matched Opportunities — sorted by fit score</div>
  {cards_html}
</main>

<script>
function toggle(id, btn) {{
  const el = document.getElementById(id);
  const isOpen = el.style.display === 'block';
  el.style.display = isOpen ? 'none' : 'block';
  btn.textContent = isOpen
    ? btn.textContent.replace('Hide','View')
    : btn.textContent.replace('View','Hide');
}}
</script>
</body>
</html>"""

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"\n✅ Report saved: {output_path}")
    return output_path
