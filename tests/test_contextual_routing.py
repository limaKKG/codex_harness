import unittest

from codex_team.selection import select_skills


class ContextualRoutingTest(unittest.TestCase):
    def check_examples(self, cases):
        for expected, titles in cases.items():
            for title in titles:
                with self.subTest(title=title):
                    self.assertEqual(select_skills(title), expected.split())

    def test_engineering_work_and_runtime_boundaries(self):
        self.check_examples({
            "backend-engineering": [
                "Make webhook delivery idempotent on retries.",
                "Add a unique index during the PostgreSQL migration.",
                "Исправь повторное списание при одновременных запросах к PostgreSQL.",
                "Реализуй REST API для экспорта отчётов.",
            ],
            "frontend-engineering": [
                "Persist the selected filters in the URL after a page reload.",
                "Restore keyboard focus on route changes in an Angular app.",
                "Добавь валидацию полей в форме регистрации.",
            ],
            "mobile-engineering": [
                "Fix the settings screen on Android after a process restart.",
                "Восстанови навигацию в приложении на iOS после возврата из фона.",
            ],
            "platform-engineering": [
                "Diagnose a failing GitHub Actions workflow.",
                "Настрой алерты на рост задержки сервиса в продакшене.",
            ],
            "security-engineering": [
                "Harden access control for invoice downloads.",
                "Проверь права доступа к отчётам других организаций.",
            ],
        })

    def test_design_architecture_and_evidence(self):
        self.check_examples({
            "design-quality": [
                "Review color contrast and focus order on the payment dialog.",
                "Оцени читаемость и контраст текста на узких экранах.",
            ],
            "architecture-docs": [
                "Map service boundaries and data flow from cart to fulfillment.",
                "Нарисуй схему взаимодействия сервисов в Mermaid.",
            ],
            "project-verification": [
                "Exercise the signup journey end to end, including a failed submission.",
                "Run the CLI smoke tests on the packaged build.",
                "Воспроизведи сбой в браузере и сохрани скриншоты.",
                "Прогони сквозные тесты возврата товара.",
            ],
        })

    def test_model_and_experiment_methods(self):
        self.check_examples({
            "nlp-engineering": [
                "Evaluate the reranker on multilingual queries.",
                "Measure hallucinations in the RAG pipeline.",
                "Подбери эмбеддинги для семантического поиска по статьям.",
            ],
            "computer-vision": [
                "Bounding boxes shift after resizing training images.",
                "Оцени качество распознавания текста на фотографиях чеков.",
            ],
            "ml-systems": [
                "Reduce GPU memory usage during training.",
                "Уменьши задержку инференса за счёт батчинга.",
            ],
            "research-lab": [
                "Run an ablation study with three random seeds.",
                "Повтори эксперимент из статьи с фиксированными параметрами.",
            ],
        })

    def test_business_decisions(self):
        self.check_examples({
            "market-research": [
                "How big is the addressable market for repair services?",
                "Сравни цены и условия трёх конкурентов в Казани.",
            ],
            "product-discovery": [
                "Find out which customer problems the proposed feature solves.",
                "Выясни, готовы ли пользователи платить за оповещения.",
            ],
            "go-to-market": [
                "Test pricing tiers and new customer acquisition channels.",
                "Как снизить отток клиентов после первого месяца?",
            ],
            "financial-analysis": [
                "Estimate the payback period for the new warehouse.",
                "Рассчитай срок окупаемости оборудования.",
            ],
            "management-accounting": [
                "Reconcile the processor settlements against bank records.",
                "Сопоставь выплаты с проводками за март.",
            ],
            "quant-trading": [
                "Include trading fees and slippage in the backtest.",
                "Пересчитай комиссии в бэктесте стратегии.",
                "Учти проскальзывание в симуляции биржевых заявок.",
            ],
        })

    def test_incidental_terms_and_neighboring_domains(self):
        self.check_examples({
            "": [
                "Schedule a Kubernetes migration meeting with the backend team.",
                "Fix a typo in the React release notes.",
                "Translate the market research report into Italian.",
                "Перенеси встречу с командой NLP на пятницу.",
                "Переименуй файл с результатами аудита безопасности.",
                "Исправь опечатку в инструкции по запуску Playwright.",
                "Generate a cover image for the travel blog.",
                "Compare angular velocity measurements.",
                "Use a clean rag to wipe the panel.",
                "Backtest our rain forecasts against historical observations.",
                "Create a tax form for new hires.",
                "Устрани проскальзывание ремня.",
                "Пригласи коллег на обсуждение деплоя.",
            ],
            "frontend-engineering": [
                "Add a dashboard widget for competitor prices.",
                "Fix React login and correct a typo in README.",
                "Исправь вход на Vue и поправь опечатку в инструкции по деплою.",
            ],
            "backend-engineering": [
                "Fix webhook retries. Then schedule a React meeting.",
                "Schedule a GitHub Actions workshop and fix concurrent writes to the database.",
            ],
            "frontend-engineering mobile-engineering": [
                "Fix the React and Android settings screens.",
                "Fix the Next.js login form on iOS Safari.",
                "Fix the Svelte login form on Android.",
                "Исправь форму входа на Vue под Android.",
            ],
            "mobile-engineering": ["Fix the React Native login form on Android."],
        })

    def test_negated_topics_do_not_erase_positive_requests(self):
        self.check_examples({
            "": [
                "Аудит безопасности не нужен.",
                "`$market-research` сейчас не требуется.",
                "$design-quality и $project-verification не нужны.",
                "$design-quality, $research-lab and `$security-engineering` are not needed.",
                "$market-research, $research-lab и $security-engineering не требуются.",
                "A security review is not required.",
            ],
            "project-verification": [
                "Используй $project-verification, $design-quality не нужен.",
                "Не подключай $research-lab, примени $project-verification.",
                "Skip $research-lab and apply $project-verification.",
            ],
            "backend-engineering": ["Нужна миграция БД, аудит безопасности не требуется."],
        })
        criteria = ["$market-research не нужен. Используй $project-verification."]
        self.assertEqual(select_skills("Fix React checkout", acceptance=criteria),
                         ["frontend-engineering", "project-verification"])
        self.assertEqual(select_skills("Fix React checkout", acceptance=criteria, requested=[]), [])

    def test_explicit_skills_survive_unrelated_refusals(self):
        for criterion in (
            "Use $project-verification — screenshots not required.",
            "Используй $project-verification — остальное не нужно.",
            "Use $project-verification even if login is not required.",
            "Используй $project-verification если подтверждение не требуется.",
            "Use $project-verification, $research-lab and $security-engineering are not needed.",
        ):
            with self.subTest(criterion=criterion):
                self.assertEqual(select_skills("Fix React checkout", acceptance=[criterion]),
                                 ["frontend-engineering", "project-verification"])

    def test_named_alternatives_and_trailing_exclusions(self):
        self.check_examples({
            "": [
                "For this review `$research-lab` isn’t required.",
                "На данном этапе $quant-trading не нужен.",
                "Neither $nlp-engineering nor $ml-systems is needed here.",
                "Leave out $computer-vision and $design-quality.",
            ],
            "project-verification": [
                "Prefer $project-verification over `$security-engineering`.",
                "Use $project-verification rather than $architecture-docs.",
                "Используй $project-verification, кроме $design-quality.",
            ],
        })

    def test_subordinate_refusals_do_not_cancel_the_main_task(self):
        self.check_examples({
            "backend-engineering": ["Fix a REST API endpoint where authentication isn't required."],
            "frontend-engineering": ["Fix React checkout even if login isn't necessary."],
            "design-quality": ["Review the UI when animations are not necessary."],
            "project-verification": ["Verify the user journey even if credentials aren’t needed."],
            "security-engineering research-lab": ["Кроме $security-engineering, подключи ещё $research-lab."],
            "": ["Skip $market-research and only $market-research."],
        })

    def test_affirmative_request_after_exclusions(self):
        for text in (
            "Instead of $market-research please apply $security-engineering.",
            "Вместо `$research-lab` и $ml-systems возьми $security-engineering.",
            "Skip $research-lab, $design-quality and $ml-systems, just use $security-engineering.",
            "Не бери $project-verification, нужна только `$security-engineering`.",
            "No new dependencies, please use $security-engineering.",
        ):
            with self.subTest(text=text):
                self.assertEqual(select_skills(text), ["security-engineering"])
                self.assertEqual(select_skills("Fix React checkout", acceptance=[text]),
                                 ["frontend-engineering", "security-engineering"])
                self.assertEqual(select_skills(text, requested=[]), [])
        self.assertEqual(select_skills("Skip $market-research, $research-lab and $design-quality."), [])

    def test_scoped_domain_pairs_keep_incidental_references_out(self):
        self.check_examples({
            "market-research": ["How big is the market for invoice tracking in Finland?"],
            "product-discovery": ["По интервью с курьерами узнай, какие проблемы чаще возникают с выплатами."],
            "design-quality": ["Продумай новый экран регистрации."],
            "mobile-engineering": ["Потерян выбранный язык в приложении iOS."],
            "computer-vision": ["Measure segmentation IoU across three lighting conditions."],
            "research-lab": ["Repeat the original benchmark on a new dataset."],
            "project-verification": ["Use a Playwright journey across the two states."],
            "quant-trading": ["Backtest the stop policy on intraday data."],
            "": [
                "How big is the market square in the old city?",
                "Найди расписание работы городского рынка.",
                "Посмотри интервью с актёрами и выпиши названия фильмов.",
                "Добавь в календарь напоминание о встрече с группой DevOps.",
                "Describe customer segmentation by annual spend.",
            ],
        })
