from hashlib import file_digest
from pathlib import Path
import re

from . import TeamError
from .capabilities import catalog
from .native_install import checked_path
from .settings import SLUG

PROFIT_AND_LOSS = (
    r"(?:p[ ]?&[ ]?l|pnl|p/l|profit and loss|income statement|опиу|отч[её]т\w* о прибылях и убытках)"
)
INVESTMENT_CHOICE = (
    r"(?:should we|whether (?:we should|to)) (?:invest|fund)|"
    r"worth (?:developing|investing in|funding)|"
    r"стоит ли (?:нам )?(?:инвестир\w*|влож\w*|вкладыва\w*|финансир\w*)|"
    r"стоит ли (?:выдел\w*|трат\w*|потрат\w*) (?:бюджет\w*|деньг\w*)"
)
P_AND_L_FORECAST = re.compile(
    rf"\b(?:(?:forecast(?:ed|ing)?|project(?:ed|ing)?|forward[- ]looking) "
    rf"(?:the |our |a )?{PROFIT_AND_LOSS}|"
    rf"{PROFIT_AND_LOSS} (?:forecasts?|projections?)|(?:прогноз\w*|планов\w*) (?:по )?{PROFIT_AND_LOSS})\b"
)

WEB_COMPONENT = re.compile(r"(?<!\w)(?:shadcn(?:/ui)?|aceternity(?: ui)?|astryx)(?!\w)")
WEB_SURFACE = re.compile(
    r"(?<!\w)(?:"
    r"(?:build|create|make|implement|develop|style|redesign|fix|update|improve|code|ship) "
    r"(?:(?!(?:api|backend|for|of|on|to|in)\b)[\w.-]+ ){0,5}"
    r"(?:landing page|homepage|home page|hero section|hero block|website|web page)|"
    r"(?:сверста\w*|сдела\w*|созда\w*|реализ\w*|разработа\w*|исправ\w*|обнов\w*) "
    r"(?:(?!(?:б[эе]кенд\w*|серверн\w*|api|для|на|у|анализ\w*)\b)[\w.-]+ ){0,4}"
    r"(?:лендинг\w*|сайт\w*|главн\w* страниц\w*|перв\w* экран\w* (?:сайт\w*|лендинг\w*)))(?!\w)"
)

DOMAIN_TERMS = {
    "market-research": (
        r"market (?:research|analysis|sizing|size|landscape)|competitive (?:analysis|landscape)|"
        r"competitors? (?:analysis|research|comparison|mapping|benchmarking|pricing|prices)|"
        r"(?:analy[sz]e|research|compare|map|benchmark|identify) (?:our |the )?(?:direct |local |major )?competitors|"
        r"(?:analy[sz]e|research|size|map) (?:the |our )?(?:target )?(?:market|competition)|"
        r"who are (?:our |the |my )?(?:main |direct |top )?competitors|tam[, /]+sam[, /]+som|"
        r"(?:исследу\w*|изучи\w*|оцен\w*|проанализиру\w*) (?:целев\w* )?рынок|"
        r"исследован\w* рынк\w*|анализ\w* рынк\w*|"
        r"(?:оцен\w*|размер\w*|объ[её]м\w*|ёмкост\w*|емкост\w*) (?:целев\w* )?рынк\w*|"
        r"конкурентн\w* анализ\w*|анализ\w* конкурентн\w* сред\w*|(?:анализ\w*|сравн\w*|изуч\w*|найти|найди|разбер\w*|карта) конкурент\w*"
    ),
    "product-discovery": (
        r"product discovery|customer (?:interviews?|discovery|research|needs|pain points?)|"
        r"user (?:interviews?|research|needs)|field (?:study|studies) (?:with|of) (?:customers|users)|"
        r"(?:identify|define|understand) (?:the |our )?target (?:users|customers)|"
        r"(?:do|would) (?:our |the )?(?:customers|users) (?:want|need)|"
        r"whether (?:our |the )?(?:users|customers) need|"
        r"(?:should we|whether to|whether we should) (?:build|launch|pursue)|"
        r"is (?:it|(?:this|the|our) (?:feature|idea|product)|this) worth (?:building|launching|pursuing)|"
        rf"{INVESTMENT_CHOICE}|(?:customer|user) feature validation|"
        r"(?:validate|test) (?:the |our )?(?:product idea|customer demand|demand|product hypothesis|feature (?:idea|concept|hypothesis|value|demand))|"
        r"jobs to be done|стоит ли (?:нам )?(?:делать|сделать|строить|создавать|запускать|разрабатывать)|"
        r"(?:проверь|провер\w*|валидир\w*) (?:гипотез\w*|спрос\w*|идею)|"
        r"исследован\w* (?:пользовател\w*|клиент\w*)|нужн\w* ли (?:клиент\w*|пользовател\w*|им эта функ\w*)|"
        r"(?:проверь|провер\w*|валидир\w*) (?:идею|нужность|ценность|востребованност\w*) (?:фич\w*|функци\w*)|"
        r"(?:кто|определ\w*|найти|найди) (?:наши |наших )?целев\w* (?:клиент\w*|пользовател\w*)|"
        r"(?:интервью|кастдев) с (?:пользовател\w*|клиент\w*)|(?:боли|потребности) (?:клиент\w*|пользовател\w*)"
    ),
    "go-to-market": (
        r"go[- ]to[- ]market|gtm (?:plan|strategy)|positioning (?:strategy|statement)|"
        r"product[- ]market fit|pmf|customer retention|retention cohorts?|cohort analysis|"
        r"когортн\w* анализ\w*|анализ\w* когорт\w*|удержани\w* (?:клиент\w*|пользовател\w*)|"
        r"соответстви\w* продукта рынку|"
        r"(?:pricing|acquisition|growth) strateg(?:y|ies)|acquisition channels?|"
        r"(?:launch|marketing|sales) strateg(?:y|ies)|"
        r"(?:choose|test|develop|define|compare) (?:our |the )?(?:positioning|pricing tiers|sales channels)|"
        r"(?:стратег\w*|план\w*) (?:выхода на рынок|продвижения|продаж|ценообразования)|"
        r"(?:позиционирован\w*|канал\w* (?:продаж|привлечения))|выход\w* на рынок"
    ),
    "financial-analysis": (
        r"financial (?:analysis|models?|forecasts?|projections?|due diligence)|"
        r"(?:unit|product|business) economics|economics (?:of|for|and)|"
        r"(?:including|include|with|evaluate|assess|model) (?:the |its )?economics|"
        r"cash[- ]flow (?:forecasts?|projections?|scenarios?)|forecast (?:the )?cash[- ]flow|"
        r"(?:evaluate|assess|compare) (?:an |the |our )?investments?|investment (?:decisions?|appraisal)|"
        rf"{INVESTMENT_CHOICE}|"
        r"cash runway|(?:company|business|enterprise|startup) valuations?|"
        r"оцен\w* инвестиц\w*|финансов\w* подушк\w*|на сколько хватит (?:денег|средств)|"
        r"break[- ]?even (?:analysis|point|price|volume)|(?:revenue|profitability|onboarding capacity) (?:forecasts?|projections?)|"
        r"юнит[- ]экономик\w*|финансов\w* (?:анализ\w*|модел\w*|прогноз\w*)|"
        r"экономик\w* (?:проект\w*|продукт\w*|бизнес\w*)|"
        r"(?:оцен\w*|посчита\w*|посчитай|рассчита\w*|уч[её]т\w*|каков[аы]?|какая) (?:его |е[её] )?экономик\w*|"
        r"(?:точк\w*|цен\w*|объ[её]м\w*) безубыточност\w*|прогноз\w* денежн\w* поток\w*"
    ),
    "management-accounting": (
        r"management account(?:ing|s)|managerial accounting|management reporting|bookkeeping|"
        r"monthly close|close (?:out )?(?:the )?(?:books|month)|cost allocations?|"
        r"budget[- ]to[- ]actual|budget (?:vs\.?|versus) actuals?|"
        r"(?:reconcile|match) (?:the |our )?(?:books|ledger|(?:bank )?deposits|payouts|payments|bank statements)|"
        r"(?:bank|ledger|deposit|payout|payment) reconciliation|"
        r"actuals? (?:vs\.?|versus) budget|budget variance(?: analysis)?|"
        rf"{PROFIT_AND_LOSS}|"
        r"управленческ\w* (?:уч[её]т\w*|отч[её]т\w*)|"
        r"план[- /]+факт\w*|распределен\w* (?:затрат\w*|расход\w*)|"
        r"закры\w* месяц\w*|бухгалтерск\w* уч[её]т\w*|уч[её]т\w* (?:расход\w*|платеж\w*)|"
        r"свер\w* (?:с банком|банковск\w* выпис\w*|поступлен\w*|выплат\w*|плат[её]ж\w*|выпис\w*|уч[её]т\w*)"
    ),
    "frontend-engineering": (
        r"front[- ]?end|react(?![- ]native\b)|next\.?js|vue|svelte|css|web ui|browser state|"
        r"(?:javascript|js|client) bundle|web vitals|hydration (?:mismatch|error)|(?:dashboard|form|checkout) (?:ui|screen)|"
        r"(?:build|implement|fix|add|refactor|update|improve|create) (?:the |a |an )?(?:[\w&/.-]+ ){0,4}(?:ui|dashboard|screen)|"
        r"фронтенд\w*|веб[- ]интерфейс\w*|(?:реализ\w*|сделай|добав\w*|почин\w*) (?:[\w&/.-]+ ){0,4}(?:экран\w*|дашборд\w*|интерфейс\w*)"
    ),
    "design-quality": (
        r"web design guidelines|(?:ui|ux|accessibility|a11y|web design) (?:review|audit)|"
        r"(?:review|audit|redesign) (?:the |our |my )?(?:ui|website|landing page|homepage)|"
        r"(?:responsive|mobile) (?:layout|design)|touch targets?|visual hierarchy|"
        r"(?:design|improve|polish) (?:[\w-]+ ){0,4}(?:landing page|homepage|website|hero)|"
        r"(?:проверь|провер\w*|аудит\w*) доступност\w* (?:форм\w*|интерфейс\w*|сайт\w*|страниц\w*)|"
        r"аудит\w* интерфейс\w*|дизайн\w* (?:сайт\w*|интерфейс\w*|лендинг\w*)|"
        r"адаптивн\w* (?:верстк\w*|вёрстк\w*|макет\w*)|"
        r"ux/ui|ui/ux|ux audit|usability (?:audit|test|review)|design system|keyboard navigation|"
        r"(?:interface|ui|web) accessibility|дизайн[- ]систем\w*|аудит\w* ux|"
        r"юзабилити[- ]тест\w*|клавиатурн\w* навигаци\w*"
    ),
    "mobile-engineering": (
        r"react[- ]native|native (?:mobile|ios|android) app|swiftui|jetpack compose|(?:ios|android) (?:app|lifecycle|deep links?)|"
        r"нативн\w* (?:мобильн\w* )?приложен\w*|приложен\w* (?:для |под )(?:ios|android)"
    ),
    "backend-engineering": (
        r"back[- ]?end|api (?:endpoint|contract|handler)|database (?:transactions?|migration)|"
        r"payment idempotency|б[эе]кенд\w*|api (?:контракт\w*|эндпоинт\w*)|миграци\w* бд|транзакц\w* (?:бд|базы данных)"
    ),
    "platform-engineering": (
        r"kubernetes|opentelemetry|devops|ci/cd|terraform|opentofu|deployment (?:pipeline|rollback)|"
        r"observability|депло[йя]\w*|наблюдаемост\w*|откат\w* релиз\w*"
    ),
    "security-engineering": (
        r"threat model(?:ing)?|security (?:audit|review|controls?)|authorization (?:audit|review)|"
        r"аудит\w* безопасност\w*|моделирован\w* угроз\w*|провер\w* авторизаци\w*"
    ),
    "nlp-engineering": (
        r"nlp|rag (?:retrieval|pipeline|evaluation)|retrieval (?:evaluation|experiment)|"
        r"(?:language model|llm) (?:fine[- ]tuning|adaptation)|"
        r"дообучен\w* (?:llm|языков\w* модел\w*)|оцен\w* (?:retrieval|поисковой выдачи)|"
        r"rag[- ](?:оцен\w*|поиск\w*|пайплайн\w*)"
    ),
    "computer-vision": (
        r"computer vision|object detection|image segmentation|optical character recognition|"
        r"компьютерн\w* зрени\w*|детекци\w* объект\w*|сегментаци\w* изображен\w*"
    ),
    "ml-systems": (
        r"mlops|model serving|training infrastructure|inference (?:service|serving|throughput)|vllm|"
        r"инфраструктур\w* обучени\w*|сервинг\w* модел\w*|пропускн\w* способност\w* инференс\w*"
    ),
    "quant-trading": (
        r"hft|high[- ]frequency trading|market making|(?:trading|strategy) backtest|"
        r"backtest(?:ing)? (?:the |our )?(?:trading|market[- ]making)|order[- ]book (?:replay|simulation)|"
        r"алгоритмическ\w* торговл\w*|б[еэ]ктест\w* (?:торгов\w* )?стратег\w*|маркет[- ]мейкинг\w*"
    ),
    "architecture-docs": r"architecture (?:diagram|documentation|decision record)|диаграмм\w* архитектур\w*|документаци\w* архитектур\w*",
    "project-verification": (
        r"executable acceptance|end[- ]to[- ]end acceptance|browser (?:verification|checks?|tests?|testing|qa)|"
        r"(?:with|in|use|run|using|via|через|в|запусти) playwright|playwright(?:$| (?:mcp|tests?|suite|checks?|trace|e2e|для|тест\w*))|"
        r"(?:check|verify|exercise|test|validate|run) (?:[\w-]+ ){0,8}in (?:the |a )?(?:real )?browser|"
        r"(?:проверь|провер\w*|протестиру\w*|тест\w*) (?:[\w-]+ ){0,7}в (?:реальном )?браузере|"
        r"сквозн\w* приёмк\w*|исполняем\w* приемочн\w* провер\w*"
    ),
    "research-lab": r"reproducible experiments?|experiment provenance|воспроизводим\w* эксперимент\w*",
}

TERMS = {name: re.compile(rf"(?<!\w)(?:{terms})(?!\w)") for name, terms in DOMAIN_TERMS.items()}
BUSINESS_SKILLS = {
    "market-research", "product-discovery", "go-to-market",
    "financial-analysis", "management-accounting",
}
MENTION = re.compile(r"(?<![\w$])\$([a-z0-9]+(?:-[a-z0-9]+)*)(?![\w-])")
CLAUSE = re.compile(
    r"[;!?\n]+|[.](?=\s|$)|\b(?:but|however|а|но|instead(?! of `?\$)|вместо(?! `?\$))\b|"
    r"(?:, ?|\b(?:and|и) )(?=(?:use|используй(?:те)?) `?\$)|"
    r"(?:, ?|\b(?:and|и) )(?=(?:also |then |также |затем )?(?:create|make|develop|research|compare|calculate|"
    r"forecast|prepare|analy[sz]e|estimate|evaluate|assess|decide|need|want|audit|implement|build|"
    r"изучи\w*|посчита\w*|подготов\w*|сравн\w*|оцен\w*|реши\w*|нужно|реализ\w*|сверста\w*|созда\w*|сделай)\b)"
)
NEGATIVE = re.compile(
    r"\b(?:(?:not|instead of|не|вместо|не применя\w*)(?= `?\$)|"
    r"do not|don't|don’t|not doing|no need (?:to|for)|no|without|exclude|skip|omit|avoid|"
    r"не нуж(?:но|ен|на|ны)|не требуется|"
    r"не (?:провер\w*|тестиру\w*|дела\w*|проводи\w*|использ\w*|анализиру\w*|"
    r"оцен\w*|добав\w*)|без|исключ\w*|пропусти\w*)\s+"
)
ENGINEERING = re.compile(
    r"\b(?:implement|build|create|code|integrate|fix|add|refactor|render|update|improve|display|"
    r"реализ\w*|сделай|добав\w*|вывед\w*|почин\w*|покаж\w*|сверста\w*|исправ\w*)\b"
)
SURFACE = re.compile(
    r"\b(?:ui|css|dashboard|screen|widget|api|endpoint|component|adapter|feature flag|"
    r"интерфейс\w*|дашборд\w*|экран\w*|виджет\w*|эндпоинт\w*|компонент\w*)\b"
)
ANALYTICAL = re.compile(
    r"\b(?:assess|prepare|reconcile|compare|calculate|analy[sz]e|estimate|should we|whether to|worth building|"
    r"evaluate|audit|изучи\w*|посчита\w*|подготов\w*|свер\w*|сравн\w*|оцен\w*|проанализиру\w*|стоит ли)\b"
)


def select_skills(text, *, requested=None, acceptance=()):
    known = {skill["name"] for skill in catalog()}
    return _select_skills(text, known, requested, acceptance)


def _select_skills(text, known, requested, acceptance):
    if requested is not None:
        if not isinstance(requested, list):
            raise TeamError("Requested skills must be a list of canonical skill names")
        seen = set()
        for name in requested:
            if not isinstance(name, str) or name not in known:
                raise TeamError(f"Unknown capability: {name!r}")
            if name in seen:
                raise TeamError(f"Duplicate capability: {name}")
            seen.add(name)
        return list(requested)
    if not isinstance(text, str):
        raise TeamError("Capability selection requires a text brief")
    known = known - {"product-team"}
    selected = _match_skills(text, known)
    if acceptance:
        extra = _match_skills("\n".join(acceptance), known, mentions_only=bool(selected))
        selected.extend(name for name in extra if name not in selected)
    return selected


def _match_skills(text, known, *, mentions_only=False):
    explicit = []
    matches = set()
    normalized = re.sub(r"[^\S\n]+", " ", text.casefold())
    for clause in CLAUSE.split(normalized):
        positive = NEGATIVE.split(clause, maxsplit=1)[0]
        for name in MENTION.findall(positive):
            if name in known and name not in explicit:
                explicit.append(name)
        if mentions_only:
            continue
        positive = MENTION.sub(" ", positive)
        engineering = ENGINEERING.search(positive)
        analytical = ANALYTICAL.search(positive)
        surface_work = engineering and SURFACE.search(positive) and (
            not analytical or engineering.start() < analytical.start()
        )
        component = WEB_COMPONENT.search(positive) and not TERMS["market-research"].search(positive)
        if (WEB_SURFACE.search(positive) or component) and not TERMS["product-discovery"].search(positive):
            matches.update(known.intersection({"design-quality", "frontend-engineering"}))
        accounting = P_AND_L_FORECAST.sub(" ", positive)
        if "financial-analysis" in known and accounting != positive and not surface_work:
            matches.add("financial-analysis")
        for name, pattern in TERMS.items():
            if name not in known or (name in BUSINESS_SKILLS and surface_work):
                continue
            if pattern.search(accounting if name == "management-accounting" else positive):
                matches.add(name)
    return explicit + sorted(matches.difference(explicit))


def evaluate_cases(cases):
    """Score task routing against a single catalog snapshot. Stages only group results."""
    if not isinstance(cases, list) or not 1 <= len(cases) <= 1000:
        raise TeamError("Skill evaluation requires 1–1000 cases")
    known = {skill["name"] for skill in catalog()}
    required = {"id", "stage", "title", "expected"}
    empty = {"total": 0, "matched": 0, "misses": 0, "false_positives": 0}
    summary, stages, sources = empty.copy(), {}, {}
    seen, results = set(), []
    for index, case in enumerate(cases, 1):
        if not isinstance(case, dict) or set(case) - {"skills", "acceptance"} != required:
            raise TeamError(f"Case {index} needs id, stage, title and expected, with optional acceptance and skills")
        key, stage = case["id"], case["stage"]
        if not isinstance(key, str) or not SLUG.fullmatch(key) or key in seen:
            raise TeamError(f"Case {index} needs a unique lowercase slug as its id")
        seen.add(key)
        if not isinstance(stage, str) or not SLUG.fullmatch(stage):
            raise TeamError(f"Case {key} needs a lowercase stage slug")
        criteria = case.get("acceptance", [])
        if not isinstance(criteria, list) or any(
            not isinstance(text, str) or not text.strip() or re.search(r"[\x00\ud800-\udfff]", text)
            for text in [case["title"], *criteria]
        ):
            raise TeamError(f"Case {key} needs a nonempty title and an array of nonempty acceptance strings")
        expected = case["expected"]
        if (not isinstance(expected, list) or any(not isinstance(name, str) or name not in known for name in expected)
                or len(set(expected)) != len(expected)):
            raise TeamError(f"Case {key} expected must be an array of distinct canonical skill names")
        if "skills" in case and not isinstance(case["skills"], list):
            raise TeamError(f"Case {key} skills must be an array of canonical skill names")
        try:
            selected = _select_skills(case["title"], known, case.get("skills"), criteria)
        except TeamError as exc:
            raise TeamError(f"Case {key} skills: {exc}") from exc
        source = "explicit" if "skills" in case else "auto"
        misses = sorted(set(expected) - set(selected))
        extras = sorted(set(selected) - set(expected))
        results.append({"id": key, "stage": stage, "skill_source": source, "expected": expected,
                        "selected": selected, "misses": misses, "false_positives": extras})
        for counts in (summary, stages.setdefault(stage, empty.copy()), sources.setdefault(source, empty.copy())):
            counts["total"] += 1
            counts["matched"] += int(not misses and not extras)
            counts["misses"] += len(misses)
            counts["false_positives"] += len(extras)
    return {"summary": summary, "by_stage": stages, "by_source": sources, "cases": results,
            "ok": summary["matched"] == summary["total"]}


def skill_guidance(names, *, repo=None, provider=None):
    if not names:
        return []
    bundled = {skill["name"]: Path(skill["path"]) for skill in catalog()}
    host_directory = {"codex": ".agents", "claude": ".claude"}.get(provider)
    repo = Path(repo).resolve() if repo is not None and host_directory else None
    guidance = []
    for name in names:
        if not isinstance(name, str) or name not in bundled:
            raise TeamError(f"Unknown capability: {name!r}")
        path = bundled[name]
        root = path.parent / name
        if not root.is_dir():
            root = path.parent
        if repo is not None:
            installed = checked_path(repo, f"{host_directory}/skills/{name}/SKILL.md")
            if installed.is_file():
                path, root = installed, installed.parent
        try:
            with path.open("rb") as source:
                digest = file_digest(source, "sha256").hexdigest()
        except OSError as exc:
            raise TeamError(f"Could not hash skill entrypoint {path}: {exc}") from exc
        guidance.append({"name": name, "path": str(path), "root": str(root), "sha256": digest})
    return guidance
