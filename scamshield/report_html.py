"""Show a report inside a notebook. The web app has its own, richer view in web/."""

from __future__ import annotations

from html import escape

from .catalogue import LEVELS_AR
from .schemas import SecurityReport

_COLORS = {"High": "#b3261e", "Medium": "#9a5b00", "Low": "#1b6b4a", "Unknown": "#4a5a63"}
_WORDS = {
    "en": {"todo": "What to do now", "why": "Evidence", "unsure": "What could not be checked", "sources": "Guidance used",
           "confidence": "Evidence completeness", "rule": "Rule", "llm": "Explanation written by the AI model from the evidence below.",
           "template": "Standard explanation, written in advance."},
    "ar": {"todo": "ماذا تفعل الآن", "why": "الأدلة", "unsure": "ما لم يمكن التحقق منه", "sources": "الإرشادات المستخدمة",
           "confidence": "اكتمال الأدلة", "rule": "القاعدة", "llm": "شرح كتبه نموذج الذكاء الاصطناعي من الأدلة التالية.",
           "template": "شرح قياسي مكتوب مسبقًا."},
}


def render(report: SecurityReport) -> str:
    """HTML for one report. Every value is escaped, because the SMS was written by a stranger."""
    arabic = report.language == "ar"
    words = _WORDS[report.language]
    level, confidence = report.verdict.risk_level.value, report.verdict.confidence.value
    color = _COLORS[level]
    title = f"مستوى الخطر: {LEVELS_AR[level]}" if arabic else f"Risk level: {level}"

    def items(rows: list[str], tag: str = "ul") -> str:
        return f"<{tag} style='margin:.3em 0;padding-inline-start:1.4em'>" + "".join(f"<li>{r}</li>" for r in rows) + f"</{tag}>"

    evidence = items([f"<b>{escape(e.id)} · {escape(e.title)}</b><br>{escape(e.detail)}" for e in report.evidence])
    points = items([f"<b>{escape(p.evidence_id)}</b>: {escape(p.why_it_matters)}" for p in report.explanation.points])
    sources = items([f"{escape(g.source_name)}: {escape(g.title)}" for g in report.guidelines])
    return (
        f"<div dir='{'rtl' if arabic else 'ltr'}' style='max-width:720px;padding:16px 20px;border:1px solid #cfd8dc;border-radius:10px;"
        f"background:#fff;color:#13262e;font:15px/1.6 system-ui,sans-serif'>"
        f"<p style='margin:0;font-size:22px;font-weight:700;color:{color}'>{escape(title)}</p>"
        f"<p style='margin:.2em 0'>{escape(report.explanation.summary)}</p>"
        f"<p style='margin:.2em 0;color:#4a5a63;font-size:13px'>{words['confidence']}: {escape(LEVELS_AR[confidence] if arabic else confidence)} · "
        f"{words['rule']}: {escape(report.verdict.rule_id)} · {words[report.explanation_source]}</p>"
        f"<h4 style='margin:1em 0 0'>{words['todo']}</h4>{items([escape(a) for a in report.explanation.recommended_actions], 'ol')}"
        f"<h4 style='margin:1em 0 0'>{words['why']}</h4>{evidence}{points if report.explanation_source == 'llm' else ''}"
        f"<h4 style='margin:1em 0 0'>{words['unsure']}</h4><p style='margin:.2em 0'>{escape(report.explanation.uncertainty)}</p>"
        + (f"<h4 style='margin:1em 0 0'>{words['sources']}</h4>{sources}" if report.guidelines else "")
        + "</div>"
    )
