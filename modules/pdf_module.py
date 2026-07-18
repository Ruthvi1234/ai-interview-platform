"""
modules/pdf_module.py — FIXED
"""

import os
from datetime import datetime
from fpdf import FPDF
from config import ActiveConfig


def clean_text(text):
    if text is None:
        return ""
    text = str(text)
    repl = {
        "\u2014": "-", "\u2013": "-", "\u2026": "...",
        "\u2713": "OK", "\u2714": "OK", "\u2718": "X",
        "\u2192": "->", "\u2022": "*", "\u2605": "*",
        "\u201c": '"', "\u201d": '"',
        "\u2018": "'", "\u2019": "'",
    }
    for a, b in repl.items():
        text = text.replace(a, b)
    return text.encode("latin-1", "replace").decode("latin-1")


def generate_pdf(interview, user):
    os.makedirs(ActiveConfig.REPORTS_DIR, exist_ok=True)
    path = os.path.join(ActiveConfig.REPORTS_DIR, f"{interview['_id']}.pdf")

    pdf = FPDF(orientation="P", unit="mm", format="A4")

    # Set margins BEFORE add_page — this is the critical fix
    pdf.set_left_margin(20)
    pdf.set_right_margin(20)
    pdf.set_top_margin(15)
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # W = usable width = 210 - 20 - 20 = 170
    W = 170

    # ── Title ──────────────────────────────────────────────────
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(W, 10, "AI Interview Report",
             new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.ln(3)

    # ── Candidate Info ─────────────────────────────────────────
    pdf.set_font("Helvetica", "", 11)
    name = clean_text(user.get("full_name", user.get("username", "N/A")))
    email = clean_text(user.get("email", "N/A"))
    domain = clean_text(interview.get("domain", ""))
    diff = clean_text(interview.get("difficulty", ""))

    completed = interview.get("completed_at", datetime.utcnow())
    date_str = completed.strftime("%B %d, %Y") if hasattr(completed, "strftime") else ""

    for line in [
        f"Candidate : {name}",
        f"Email     : {email}",
        f"Domain    : {domain}",
        f"Difficulty: {diff}",
        f"Date      : {date_str}",
    ]:
        pdf.cell(W, 7, clean_text(line), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)

    # ── Session Scores ─────────────────────────────────────────
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(W, 8, "Session Scores", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)

    scores = interview.get("session_scores", {})
    labels = {
        "avg_overall":       "Overall",
        "avg_technical":     "Technical",
        "avg_communication": "Communication",
        "avg_confidence":    "Confidence",
    }
    for key, label in labels.items():
        val = int(scores.get(key, 0))
        pdf.cell(60, 6, f"{label}:")
        pdf.cell(W - 60, 6, f"{val} / 100", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)

    # ── Questions ──────────────────────────────────────────────
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(W, 8, "Question Breakdown", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    for i, q in enumerate(interview.get("questions", []), 1):
        ev = q.get("evaluation") or {}

        # Question header
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_fill_color(220, 230, 255)
        pdf.cell(W, 7,
                 f"  Q{i}  |  {domain}  |  {diff}",
                 fill=True, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)

        # Question text
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_fill_color(255, 255, 255)
        pdf.multi_cell(W, 5,
                       "Q: " + clean_text(q.get("question_text", "")))
        pdf.ln(1)

        # Answer
        pdf.set_font("Helvetica", "", 9)
        ans = clean_text(q.get("user_answer") or "(No answer provided)")
        if len(ans) > 400:
            ans = ans[:400] + "..."
        atype = clean_text(q.get("answer_type", "typed"))
        pdf.multi_cell(W, 5, f"Answer ({atype}): {ans}")
        pdf.ln(1)

        # Score line
        pdf.set_font("Helvetica", "B", 9)
        parts = []
        for sk, sl in [
            ("overall_score",       "Overall"),
            ("technical_score",     "Tech"),
            ("communication_score", "Comm"),
            ("confidence_score",    "Conf"),
        ]:
            parts.append(f"{sl}: {int(ev.get(sk, 0))}/100")
        pdf.cell(W, 6, "  |  ".join(parts),
                 new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)

        # Feedback
        fb = clean_text(ev.get("feedback", ""))
        if fb:
            pdf.set_font("Helvetica", "I", 9)
            pdf.multi_cell(W, 5, "Feedback: " + fb)
            pdf.ln(1)

        # Strengths
        for st in ev.get("strengths", []):
            pdf.set_font("Helvetica", "", 9)
            pdf.multi_cell(W, 5, "+ " + clean_text(st))

        # Improvements
        for im in ev.get("improvements", []):
            pdf.set_font("Helvetica", "", 9)
            pdf.multi_cell(W, 5, "-> " + clean_text(im))

        # Hints
        hints = clean_text(ev.get("ideal_answer_hints", ""))
        if hints:
            if len(hints) > 250:
                hints = hints[:250] + "..."
            pdf.set_font("Helvetica", "I", 9)
            pdf.multi_cell(W, 5, "Key points: " + hints)

        pdf.ln(6)

    # ── Footer ─────────────────────────────────────────────────
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(140, 140, 140)
    pdf.cell(W, 6,
             "Generated by AI Interview Platform - Powered by Google Gemini",
             align="C")

    pdf.output(path)
    return path
