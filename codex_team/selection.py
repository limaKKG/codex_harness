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

WEB_FRAMEWORKS = (
    r"angular (?:apps?|router|components?|forms?)|tailwind css|tailwindcss|web components?|"
    r"front[- ]?end|react(?![- ]native\b)|next\.?js|vue|svelte|css|фронтенд\w*"
)

DOMAIN_TERMS = {
    "market-research": (
        r"addressable market|market (?:potential|opportunity|share|demand)|"
        r"competitive intelligence|competitor[s’']* (?:offers?|features?|products?|alternatives?)|"
        r"дол[яию] рынк\w*|рыночн\w* (?:потенциал\w*|ниш\w*)|(?:цен\w*|тариф\w*|предложени\w*) конкурент\w*|"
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
        r"jtbd|(?:user|customer|buyer) (?:problems?|pain[s]?|feedback|personas?|journey interviews?)|"
        r"interviews? with (?:potential |existing )?(?:customers|users|buyers)|willingness to pay|"
        r"(?:user|customer)s? (?:would|will|are willing to) pay|"
        r"кастдев\w*|продуктов\w* гипотез\w*|(?:проблем\w*|боль|задач\w*) (?:клиент\w*|пользовател\w*)|"
        r"готов\w* (?:ли )?(?:\w+ ){0,3}платить|есть ли спрос|кому нуж\w* (?:эт\w* )?(?:функци\w*|продукт\w*|сервис\w*)|"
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
        r"launch (?:plan|campaign)|pricing (?:tiers?|experiments?|plans?)|(?:customer|user) churn|churn rate|"
        r"(?:отток\w*|привлечени\w*) (?:клиент\w*|пользовател\w*)|план\w* запуск\w* продукт\w*|"
        r"тарифн\w* (?:сетк\w*|план\w*)|ценов\w* стратег\w*|"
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
        r"payback period|burn rate|net present value|discounted cash flow|gross margin|contribution margin|"
        r"(?:срок\w* )?окупаемост\w*|денежн\w* поток\w*|маржинальн\w* (?:прибыл\w*|доход\w*)|"
        r"прогноз\w* (?:выручк\w*|прибыли|затрат\w*|продаж\w*)|финансов\w* (?:план\w*|сценари\w*)|"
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
        r"month[- ]end close|journal entries|general ledger|settlement reconciliation|"
        r"(?:сверк\w*|сопостав\w*) (?:выплат\w*|платеж\w*|провод\w*|выписк\w*)|закрыти\w* период\w*|"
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
        rf"{WEB_FRAMEWORKS}|web ui|browser state|"
        r"client[- ]side (?:rendering|routing|validation|state)|"
        r"form validation|в[её]рстк\w* (?:страниц\w*|форм\w*)|состояни\w* интерфейс\w*|"
        r"(?:javascript|js|client) bundle|web vitals|hydration (?:mismatch|error)|(?:dashboard|form|checkout) (?:ui|screen)|"
        r"(?:build|implement|fix|add|refactor|update|improve|create) (?:the |a |an )?(?:[\w&/.-]+ ){0,4}(?:ui|dashboard|screen)|"
        r"веб[- ]интерфейс\w*|(?:реализ\w*|сделай|добав\w*|почин\w*) (?:[\w&/.-]+ ){0,4}(?:экран\w*|дашборд\w*|интерфейс\w*)"
    ),
    "design-quality": (
        r"(?:design|prototype) (?:a |the )?(?:screen|user interface|checkout flow)|"
        r"(?:спроектиру\w*|нарису\w*|продумай) (?:\w+ ){0,2}(?:экран\w*|макет\w*|интерфейс\w* пользователя)|"
        r"wireframes?|wcag|screen reader\w*|(?:focus|tab) order|(?:colou?r|text) contrast|accessible (?:ui|forms?)|"
        r"(?:review|audit|assess|check|improve) (?:the )?(?:accessibility|usability|ux|visual design)|"
        r"контраст\w* (?:текст\w*|цвет\w*)|поряд\w* (?:фокус\w*|табуляци\w*)|экранн\w* диктор\w*|"
        r"(?:макет\w*|прототип\w*|редизайн\w*) (?:страниц\w*|экран\w*|сайт\w*|интерфейс\w*)|"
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
        r"flutter|universal links?|app lifecycle|push[- ]notifications?|deep[- ]linking|"
        r"пуш[- ]уведомлен\w*|диплинк\w*|мобильн\w* приложени\w*|"
        r"react[- ]native|native (?:mobile|ios|android) app|swiftui|jetpack compose|(?:ios|android) (?:app|lifecycle|deep links?)|"
        r"нативн\w* (?:мобильн\w* )?приложен\w*|приложен\w* (?:для |под )?(?:ios|android)"
    ),
    "backend-engineering": (
        r"webhooks?|idempoten\w*|(?:rest(?:ful)?|graphql) api\w*|http (?:routes?|handlers?|endpoints?)|"
        r"(?:database|schema|sql|postgres(?:ql)?) migrations?|background (?:jobs?|workers?)|"
        r"веб[- ]?хук\w*|идемпотент\w*|фонов\w* (?:задач\w*|обработчик\w*)|миграци\w* (?:схем\w*|баз\w*)|"
        r"back[- ]?end|api (?:endpoint|contract|handler)|database (?:transactions?|migration)|"
        r"payment idempotency|б[эе]кенд\w*|api (?:контракт\w*|эндпоинт\w*)|миграци\w* бд|транзакц\w* (?:бд|базы данных)"
    ),
    "platform-engineering": (
        r"github actions|gitlab ci|ci (?:pipeline|build|workflow)|docker(?:file| compose)?|k8s|helm charts?|"
        r"prometheus|grafana|distributed tracing|(?:canary|blue[- ]green) (?:deployment|rollout)|"
        r"мониторинг\w* сервис\w*|разв[её]ртывани\w*|распредел[её]нн\w* трассировк\w*|"
        r"kubernetes|opentelemetry|devops|ci/cd|terraform|opentofu|deployment (?:pipeline|rollback)|"
        r"observability|депло[йя]\w*|наблюдаемост\w*|откат\w* релиз\w*"
    ),
    "security-engineering": (
        r"access control\w*|rbac|least privilege|permissions? checks?|(?:rotate|redact) (?:api keys|secrets)|"
        r"(?:контрол\w*|прав\w*|разграничен\w*|проверк\w*) доступ\w*|модел\w* угроз\w*|"
        r"провер\w* аутентификаци\w*|утечк\w* (?:секрет\w*|токен\w*)|"
        r"threat model(?:ing)?|security (?:audit|review|controls?)|authorization (?:audit|review)|"
        r"аудит\w* безопасност\w*|моделирован\w* угроз\w*|провер\w* авторизаци\w*"
    ),
    "nlp-engineering": (
        r"rag[- ](?:retrieval|pipeline|eval\w*|system|chatbot|оцен\w*|поиск\w*|пайплайн\w*)|"
        r"rerank(?:er|ers|ing)|semantic search|(?:text|sentence|query) embeddings?|"
        r"(?:text|intent|sentiment) classification|named entity recognition|fine[- ]tune (?:an? |the )?(?:llm|bert)|"
        r"эмбеддинг\w*|реранк\w*|семантическ\w* поиск\w*|классификаци\w* (?:текст\w*|сообщени\w*|запрос\w*)|"
        r"nlp|retrieval (?:evaluation|experiment)|"
        r"(?:language model|llm) (?:fine[- ]tuning|adaptation)|"
        r"дообучен\w* (?:llm|языков\w* модел\w*)|оцен\w* (?:retrieval|поисковой выдачи)"
    ),
    "computer-vision": (
        r"ocr|yolov?\d+|bounding box(?:es)?|(?:image|video) (?:classification|annotations?|recognition)|"
        r"распознавани\w* (?:текст\w*|изображени\w*|объект\w*)|разметк\w* (?:кадр\w*|изображени\w*)|"
        r"(?:обнаружени\w*|отслеживани\w*) объект\w*|классификаци\w* изображени\w*|"
        r"computer vision|object detection|image segmentation|optical character recognition|"
        r"компьютерн\w* зрени\w*|детекци\w* объект\w*|сегментаци\w* изображен\w*"
    ),
    "ml-systems": (
        r"(?:training|inference) (?:latency|throughput|speed|pipeline)|model (?:deployment|packaging)|"
        r"cuda (?:oom|out of memory)|(?:задержк\w*|ускорени\w*|скорост\w*) (?:инференс\w*|обучени\w* модел\w*)|"
        r"mlops|model serving|training infrastructure|inference (?:service|serving|throughput)|vllm|"
        r"инфраструктур\w* обучени\w*|сервинг\w* модел\w*|пропускн\w* способност\w* инференс\w*"
    ),
    "quant-trading": (
        r"order[- ]book (?:replay|simulation)|market microstructure|look[- ]ahead bias|"
        r"биржев\w* (?:стакан\w*|заявк\w*)|торгов\w* стратег\w*|"
        r"hft|high[- ]frequency trading|market making|"
        r"алгоритмическ\w* торговл\w*|маркет[- ]мейкинг\w*"
    ),
    "architecture-docs": (
        r"architecture (?:diagrams?|documentation|decision records?|map)|service boundar(?:y|ies)|"
        r"(?:sequence|component|deployment|system|data[- ]flow|c4) diagrams?|"
        r"(?:диаграмм\w*|документаци\w*|схем\w*) архитектур\w*|границ\w* сервис\w*|"
        r"диаграмм\w* (?:последовательност\w*|компонент\w*)|схем\w* взаимодействи\w* сервис\w*"
    ),
    "project-verification": (
        r"e2e|end[- ]to[- ]end (?:checks?|tests?|testing|verification)|"
        r"(?:acceptance|smoke|integration|regression) (?:tests?|testing|checks?|suite)|"
        r"verification profile|сквозн\w* (?:тест\w*|проверк\w*)|"
        r"(?:регрессионн\w*|при[её]мочн\w*|интеграционн\w*) тест\w*|профил\w* верификаци\w*|"
        r"executable acceptance|end[- ]to[- ]end acceptance|browser (?:verification|checks?|tests?|testing|qa)|"
        r"(?:with|in|use|run|using|via|через|в|запусти) playwright|"
        r"playwright(?:$| (?:browser|journey|mcp|tests?|suite|checks?|trace|e2e|для|тест\w*))|"
        r"(?:check|verify|exercise|test|validate|run) (?:[\w-]+ ){0,8}in (?:the |a )?(?:real )?browser|"
        r"(?:проверь|провер\w*|протестиру\w*|тест\w*) (?:[\w-]+ ){0,7}в (?:реальном )?браузере|"
        r"сквозн\w* приёмк\w*|исполняем\w* приемочн\w* провер\w*"
    ),
    "research-lab": (
        r"(?:reproducible|controlled) experiments?|experiment provenance|ablation (?:stud(?:y|ies)|experiments?)|"
        r"(?:replicate|reproduce) (?:the |a )?(?:paper|experiment|study|results)|"
        r"(?:воспроизводим\w*|контролируем\w*|абляционн\w*|повтори\w*|воспроизвед\w*) эксперимент\w*"
    ),
}


def _terms(terms):
    return re.compile(rf"(?<!\w)(?:{terms})(?!\w)")


TERMS = {name: _terms(terms) for name, terms in DOMAIN_TERMS.items()}
BUSINESS_SKILLS = {
    "market-research", "product-discovery", "go-to-market",
    "financial-analysis", "management-accounting",
}
MENTION = re.compile(r"(?<![\w$])\$([a-z0-9]+(?:-[a-z0-9]+)*)(?![\w-])")
NAMED_SKILL = rf"`?{MENTION.pattern}`?"
SKILL_LIST = rf"{NAMED_SKILL}(?:(?:, ?(?:(?:and|or|и|или) )?| (?:and|or|и|или) ){NAMED_SKILL})*"
# Require an affirmative cue before resuming after an exclusion. A bare
# continuation ("skip $a, $b and $c") still belongs to the excluded list.
REQUEST = (
    r"(?:(?:please|then|also|just|only|лучше|пожалуйста|затем|только) )?"
    r"(?:(?:use|apply|invoke|include|choose|pick|(?:используй|примени|подключи|возьми)(?:те)?) (?:only |только )?|"
    r"нуж(?:на|но|ен|ны) (?:только |использовать |применить |подключить )?)`?\$"
)
LEADING_ALTERNATIVE = re.compile(rf"^ *(?:instead of|rather than|вместо) {SKILL_LIST} (?={REQUEST})")
CLAUSE = re.compile(
    r"[;!?\n]+|[.](?=\s|$)| [—–-] |\b(?:but|however|а|но|instead(?! of `?\$)|вместо(?! `?\$))\b|"
    r", ?(?=(?:only|только) `?\$)|"
    rf"(?:, ?|\b(?:and|и) )(?={REQUEST})|"
    r"(?:, ?|\b(?:and|и) )(?=(?:also |then |также |затем )?(?:create|make|develop|research|compare|calculate|"
    r"forecast|prepare|analy[sz]e|estimate|evaluate|assess|decide|need|want|audit|implement|build|"
    r"fix|verify|run|schedule|translate|proofread|correct|проверь|запусти|исправь|поправь|переведи|назначь|"
    r"изучи\w*|посчита\w*|подготов\w*|сравн\w*|оцен\w*|реши\w*|нужно|реализ\w*|сверста\w*|созда\w*|сделай)\b)"
)
NEGATIVE = re.compile(
    r"\b(?:(?:not|instead of|rather than|except(?: for)?|neither|leave out|не|вместо|"
    r"за исключением|не применя\w*)(?= `?\$)|"
    r"do not|don't|don’t|not doing|no need (?:to|for)|no|without|exclude|skip|omit|avoid|"
    r"не нуж(?:но|ен|на|ны)|не требу(?:ется|ются)|не надо|"
    r"не (?:провер\w*|тестиру\w*|дела\w*|проводи\w*|использ\w*|анализиру\w*|"
    r"оцен\w*|добав\w*|применя\w*|подключа\w*|запуска\w*|бери)|без|исключ\w*|пропусти\w*)\s+"
)
PREFERENCE = re.compile(
    rf"\b((?:prefer|choose|pick) {NAMED_SKILL}) (?:over|to) (?={NAMED_SKILL})"
)
# Leading "кроме" can mean "in addition to". Only treat it as an
# exception following a named method.
EXCEPTION = re.compile(rf"({NAMED_SKILL}),? кроме (?={NAMED_SKILL})")
# A trailing refusal can govern a noun phrase or a list of named methods.
# Never consume a separate explicit request such as "Use $x if login is not required".
REFUSAL = (
    r"не (?:нуж(?:но|ен|на|ны)|требу(?:ется|ются)|надо|использ\w*|применя\w*|подключа\w*|запуска\w*)|"
    r"not (?:required|needed|requested)"
)
TRAILING_NEGATIVE = re.compile(
    rf"(?:(?:^|,) *[^,$]*\b(?:{REFUSAL})|"
    rf"(?:(?:^|,) *{SKILL_LIST}|{NAMED_SKILL}) (?:(?:is|are|сейчас|здесь|пока) )?"
    rf"(?:{REFUSAL}|not necessary|(?:is|are)n['’]t (?:required|needed|requested|necessary)|unnecessary))"
    r"(?= *(?:,|$))"
)
CLERICAL = _terms(
    r"typos?|proofread\w*|misspell\w*|spelling|опечатк\w*|орфограф\w*|вычита\w*|"
    r"(?:translate|rename|move|archive|format) (?:[\w.-]+ ){0,5}(?:file|report|readme|notes|ticket|folder|document)|"
    r"(?:переведи|переимен\w*|перемест\w*|отформатир\w*) (?:[\w.-]+ ){0,4}(?:файл\w*|отч[её]т\w*|readme|текст\w*|документ\w*|папк\w*)|"
    r"(?:add|set|create) (?:a )?(?:calendar reminder|meeting reminder) (?:for|about|at|on)|"
    r"(?:добав\w*|постав\w*|созда\w*) (?:\w+ ){0,4}(?:напоминани\w* о встреч\w*|встреч\w* в календар\w*)|"
    r"(?:schedule|reschedule|book|move|organize|cancel|invite) (?:[\w.-]+ ){0,7}(?:meeting|call|workshop|sync|interview)|"
    r"(?:перенес\w*|запланир\w*|назнач\w*|организ\w*|приглас\w*|отмен\w*) (?:[\w.-]+ ){0,6}(?:встреч\w*|созвон\w*|обсужден\w*|интервью)"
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

# Weaker vocabulary needs a second signal in the same clause. Keep these
# separate from distinctive domain phrases so either word order works.
CHANGE = _terms(
    rf"{ENGINEERING.pattern}|change|optimi[sz]e|debug|diagnose|support|prevent|persist|restore|configure|"
    r"repair|handle|protect|secure|migrate|deploy|reduce|speed up|enable|"
    r"настро\w*|разработа\w*|измен\w*|восстанов\w*|оптимизир\w*|ускор\w*|устран\w*|внедр\w*|сохран\w*"
)
CHECK = _terms(
    r"review|audit|inspect|verify|exercise|test|check|validate|run|reproduce|assess|evaluate|"
    r"провер\w*|оцени\w*|тестир\w*|протестир\w*|воспроизвед\w*|прогони\w*|прогнать|запусти\w*|аудит\w*"
)
RESEARCH = _terms(
    rf"{ANALYTICAL.pattern}|find|identify|size|map|rank|research|study|benchmark|how (?:big|large|many)|"
    r"найди\w*|найти|исследу\w*|собер\w*|изуч\w*|выясн\w*|сопостав\w*|рассчита\w*|сколько"
)
CONTEXT = {
    "backend-engineering": (CHANGE, _terms(
        r"api|endpoints?|postgres(?:ql)?|mysql|sql|database|message queue|эндпоинт\w*|бд|баз\w* данных"
    )),
    "frontend-engineering": (CHANGE, _terms(
        r"(?:web|login|signup|registration|checkout) forms?|dropdowns?|modals?|buttons?|page reload|browser history|url parameters?|"
        r"модальн\w* окн\w*|кнопк\w*|форм\w* (?:входа|регистрации|оплаты)|пол[ея] ввод\w*|фильтр\w* на страниц\w*"
    )),
    "mobile-engineering": (CHANGE, _terms(r"ios|android|kotlin|swift|mobile app|айфон\w*|андроид\w*")),
    "platform-engineering": (CHANGE, _terms(
        r"ci|alerts?|rollback|deployments?|rollouts?|load balancer|production monitoring|"
        r"алерт\w*|оповещени\w* о сбоях|откат\w*|мониторинг\w*|пайплайн\w* сборк\w*"
    )),
    "security-engineering": (_terms(rf"{CHECK.pattern}|harden|secure|protect|restrict|защит\w*|огранич\w*"), _terms(
        r"authori[sz]ation|authentication|permissions?|secrets?|tenant isolation|access rights?|"
        r"безопасност\w*|авторизаци\w*|аутентификаци\w*|доступ\w* к|секрет\w*"
    )),
    "architecture-docs": (_terms(
        r"map|draw|diagram|document|describe|update|design|record|render|sketch|"
        r"опиш\w*|зафиксир\w*|постро\w*|нарису\w*|обнов\w*|покаж\w*|состав\w*"
    ), _terms(
        r"architecture|data flows?|system components?|service dependencies|mermaid|c4|adr|"
        r"архитектур\w*|поток\w* данных|связ\w* сервис\w*|карт\w* сервис\w*"
    )),
    "design-quality": (_terms(rf"{CHECK.pattern}|design|improve|redesign|улучш\w*|спроектиру\w*"), _terms(
        r"ux|a11y|accessibility|usability|typography|responsive layout|visual hierarchy|"
        r"типографик\w*|юзабилити|визуальн\w* иерархи\w*|удобств\w* интерфейс\w*"
    )),
    "project-verification": (CHECK, _terms(
        r"browser|playwright|cypress|selenium|end[- ]to[- ]end|user (?:journeys?|flows?)|acceptance criteria|"
        r"браузер\w*|пользовательск\w* (?:пут\w*|сценари\w*)|критери\w* при[её]мки|сквозн\w* сценари\w*"
    )),
    "nlp-engineering": (_terms(rf"{CHECK.pattern}|train|tune|improve|дообучи\w*|обучи\w*|улучш\w*"), _terms(
        r"llm|embeddings?|retrieval|language models?|tokenizer\w*|языков\w* модел\w*|токенизатор\w*"
    )),
    "computer-vision": (_terms(r"segmentation|сегментаци\w*"), _terms(
        r"masks?|pixels?|photographs?|images?|iou|маск\w*|пиксел\w*|снимк\w*|фотографи\w*"
    )),
    "research-lab": (_terms(r"reproduce|replicate|repeat|воспроизвед\w*|повтори\w*"), _terms(
        r"benchmarks?|paper['’]s|ablations?|experiments?|бенчмарк\w*|результат\w* статьи|эксперимент\w*"
    )),
    "product-discovery": (_terms(r"interviews?|интервью"), _terms(
        r"workflows?|pain points?|friction|user needs|what blocks|"
        r"что мешает|проблем\w*|потребност\w*|гипотез\w*|продукт\w*|затруднени\w*"
    )),
    "ml-systems": (_terms(
        r"training|inference|train|model|обучени\w*|инференс\w*|модел\w*"
    ), _terms(
        r"gpu|cuda|vram|batching|latency|throughput|quantization|oom|"
        r"видеопамят\w*|батч\w*|задержк\w*|квантизаци\w*|пропускн\w* способност\w*"
    )),
    "quant-trading": (_terms(r"backtest\w*|order[- ]book|б[еэ]ктест\w*|проскальзывани\w*"), _terms(
        r"trad(?:e|ing)|strategy|market[- ]making|fees|slippage|fills|execution|intraday|futures|equities|"
        r"торгов\w*|биржев\w*|стратег\w*|комисси\w*|сделк\w*"
    )),
    "market-research": (RESEARCH, _terms(
        r"competitors?|market size|target market|market for|"
        r"конкурент(?:[аыу]|ов|ами|ам)?|(?:игрок\w*|динамик\w*|потенциал\w*|структур\w*) рынка|рынок (?:для|сбыта|услуг|товаров)"
    )),
    "financial-analysis": (RESEARCH, _terms(
        r"roi|npv|irr|ltv|cac|profitability|break[- ]?even|cash flow|runway|рентабельност\w*|маржинальност\w*"
    )),
    "management-accounting": (_terms(r"reconcile|match|сопостав\w*|свер\w*"), _terms(
        r"settlements?|bank records?|bank statements?|payouts?|ledger|проводк\w*|выписк\w*|выплат\w*"
    )),
}
WEB_STACK = _terms(rf"{WEB_FRAMEWORKS}|web|browser|веб|браузер\w*")


DESIGN_DOCUMENT = _terms(r"design\.md")
DESIGN_SOURCE = _terms(
    r"design (?:tokens?|system|language)|visual (?:language|system|identity)|theme tokens?|"
    r"дизайн[- ]систем\w*|дизайн[- ]токен\w*|токен\w* (?:дизайна|темы)|визуальн\w* (?:язык\w*|стил\w*)"
)
EXTRACT = _terms(
    r"extract|document|derive|reverse[- ]engineer|capture|inventory|pull|collect|recover|infer|"
    r"извлек\w*|вытащ\w*|собер\w*|восстанов\w*|опиш\w*|зафиксир\w*|задокументир\w*|сними\w*|выдел\w*"
)
WRITE_DESIGN = _terms(
    r"(?:write|create|generate|update|produce|build|make|compile|refresh|export|convert|synthesize|"
    r"состав\w*|созда\w*|обнов\w*|подготов\w*|оформ\w*|сдела\w*|сформир\w*|напиш\w*|перенес\w*) "
    r"(?:(?!(?:from|using|with|links?|по|из|ссылк\w*)\b)[\w.-]+ ){0,5}`?design\.md|"
    r"(?:into|as) (?:a |an )?`?design\.md"
)
STITCH_SOURCE = _terms(
    r"google stitch|stitch (?:html|ui|exports?|handoffs?|mock[- ]?ups?|screens?|designs?|layouts?|"
    r"prototypes?|artboards?|files?|макет\w*|экспорт\w*)|(?:from|against|by|из|от|с) stitch|"
    r"(?:макет\w*|дизайн\w*|экспорт\w*|экран\w*|выгрузк\w*) stitch"
)
WEB_HANDOFF = _terms(
    r"html|css|ui|exports?|handoffs?|mock[- ]?ups?|screens?|designs?|layouts?|prototypes?|"
    r"artboards?|components?|pages?|site|website|dashboard|app|react|vue|svelte|next\.?js|"
    r"макет\w*|дизайн\w*|экспорт\w*|экран\w*|выгрузк\w*|верстк\w*|вёрстк\w*|страниц\w*|"
    r"компонент\w*|интерфейс\w*|сайт\w*|приложени\w*"
)
IMPLEMENT_DESIGN = _terms(
    r"implement|match|compare|verify|audit|check|adapt|convert|turn|translate|port|rebuild|recreate|"
    r"integrate|apply|replicate|wire|sync|synchronize|reconcile|bring|code|build|update|align|render|reproduce|"
    r"to (?:react|vue|svelte|next\.?js|html|code)|"
    r"сверста\w*|реализ\w*|перенес\w*|сравн\w*|сопостав\w*|сверь\w*|провер\w*|адаптир\w*|"
    r"преврат\w*|преобраз\w*|внедр\w*|подгон\w*|синхронизир\w*|повтор\w*|интегрир\w*"
)
STITCH_OTHER = _terms(
    r"stitch (?:data|pipeline|etl|mcp|api|oauth|server|credentials)|"
    r"(?:upload|publish|send|push|generate|export|create|build|загруз\w*|отправ\w*|сгенерир\w*|созда\w*) "
    r".{0,80}?(?:to|into|in|в) (?:google )?stitch"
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
        clause = LEADING_ALTERNATIVE.sub("", clause)
        clause = PREFERENCE.sub(r"\1 instead of ", clause)
        clause = EXCEPTION.sub(r"\1 except ", clause)
        positive = NEGATIVE.split(TRAILING_NEGATIVE.sub(" ", clause), maxsplit=1)[0]
        for name in MENTION.findall(positive):
            if name in known and name not in explicit:
                explicit.append(name)
        if mentions_only or CLERICAL.search(positive):
            continue
        positive = MENTION.sub(" ", positive)
        contextual = {name for name, (action, topic) in CONTEXT.items()
                      if topic.search(positive) and action.search(positive)}
        mobile = "mobile-engineering" in contextual or TERMS["mobile-engineering"].search(positive)
        engineering = ENGINEERING.search(positive)
        analytical = ANALYTICAL.search(positive)
        surface_work = engineering and SURFACE.search(positive) and (
            not analytical or engineering.start() < analytical.start()
        )
        component = WEB_COMPONENT.search(positive) and not TERMS["market-research"].search(positive)
        if (WEB_SURFACE.search(positive) or component) and not TERMS["product-discovery"].search(positive):
            matches.update(known.intersection({"design-quality", "frontend-engineering"}))
        if "design-md" in known and (WRITE_DESIGN.search(positive) or
                (EXTRACT.search(positive) and (DESIGN_DOCUMENT.search(positive) or DESIGN_SOURCE.search(positive)))):
            matches.add("design-md")
        if ("stitch-ui" in known and STITCH_SOURCE.search(positive) and WEB_HANDOFF.search(positive)
                and IMPLEMENT_DESIGN.search(positive) and not STITCH_OTHER.search(positive)):
            matches.add("stitch-ui")
        accounting = P_AND_L_FORECAST.sub(" ", positive)
        if "financial-analysis" in known and accounting != positive and not surface_work:
            matches.add("financial-analysis")
        for name, pattern in TERMS.items():
            if name not in known or (name in BUSINESS_SKILLS and surface_work):
                continue
            if name == "frontend-engineering" and mobile and not WEB_STACK.search(positive):
                continue
            if name in contextual or pattern.search(accounting if name == "management-accounting" else positive):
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
    host_directory = {"codex": ".agents", "claude": ".claude", "antigravity": ".agents"}.get(provider)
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
