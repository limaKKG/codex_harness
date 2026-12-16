import re


PURPOSES = ("research", "diagnosis", "review", "implementation", "routine", "specialist", "visual")
COMPLEXITIES = ("normal", "complex", "critical")
RESEARCHERS = {"team_researcher", "market_researcher", "ux_researcher", "legal_researcher"}
VISUAL_ROLES = {"team_designer", "ui_designer"}
TITLE_HINTS = (
    ("routine", r"(?:normalize|deduplicate|format|sort|filter|нормализ\w*|отформатир\w*|сортир\w*) (?:[\w-]+ ){0,2}(?:logs?|records|csv|json|лог\w*|запис\w*)"),
    ("diagnosis", r"root cause|diagnos\w*|investigate (?:the )?(?:failure|incident)|первопричин\w*|диагност\w*"),
    ("research", r"research|evidence synthesis|literature (?:review|survey)|исслед\w*|обзор литератур\w*"),
    ("review", r"code review|review (?:the |this )?(?:patch|diff|change|pr)|ревью|провер\w* (?:код|патч)"),
    ("visual", r"screenshots?|visual (?:qa|check|inspection|regression)|browser (?:journey|check|verification)|скриншот\w*|в браузере"),
)


def infer_purpose(role, task):
    if role == "team_reviewer":
        return "review"
    title = task.get("title", "").casefold()
    for purpose, pattern in TITLE_HINTS:
        if task.get("mode") == "write" and purpose in {"routine", "visual"}:
            continue
        if re.search(rf"(?<!\w)(?:{pattern})(?!\w)", title):
            return purpose
    if role in RESEARCHERS:
        return "research"
    if role in VISUAL_ROLES and task.get("mode") != "write":
        return "visual"
    if role == "team_builder" or (task.get("mode") == "write" and role in VISUAL_ROLES):
        return "implementation"
    return "specialist"


def adaptive_tier(phase, role, task, *, attempt=0, fallback="standard"):
    complexity = task.get("complexity", "normal")
    elevated = complexity != "normal" or attempt > 0
    if phase in {"audit", "council", "repair"}:
        return "deep"
    if phase in {"review", "challenge", "delivery", "qa_plan"}:
        return "deep" if elevated else "review"
    if phase != "work":
        return "deep" if attempt or fallback == "deep" else fallback
    purpose = task.get("purpose") or infer_purpose(role, task)
    if purpose == "research":
        return "frontier" if elevated else "deep"
    if purpose == "review":
        return "deep" if elevated else "review"
    if purpose == "diagnosis":
        return "frontier" if complexity == "critical" or attempt >= 2 else "deep"
    if attempt >= 2 or complexity == "critical":
        return "deep"
    if purpose == "implementation" or (purpose == "specialist" and fallback == "code"):
        return "hard_code" if elevated else "code"
    if purpose == "visual":
        return "deep" if elevated else "visual"
    if purpose == "routine":
        return "standard" if elevated else "fast"
    if elevated or role in RESEARCHERS:
        return "deep"
    return fallback
