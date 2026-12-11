# Changelog

Significant changes to the Personalized Nutrition Chatbot are recorded here, newest first, following the categories of Keep a Changelog. Test counts are historical recorded results, not new executions.

## 2026-12-11

### Added
- Working native Open WebUI 0.7.2 integration on macOS with Groq-hosted `openai/gpt-oss-120b`, seven callable operations and six core nutrition tools.
- Ranked meal planning with up to 20,000 combinations per day and three category-filtered candidates per meal query. Cross-day ranking adds 1.5 per previous recipe selection without relaxing nutritional bounds. Sequential bounded search does not guarantee variety or optimality.
- Shared in-memory recipe caches: 256 details for 24 hours and 128 search responses for one hour. LRU eviction, expiry and deep copies protect cache integrity. Hits bypass network accounting; misses obey rate limits. Failed retrievals and personal calculator results are not cached. Concurrent misses can duplicate requests; caches reset on restart.
- Weekly planning integration fixture: seven validated days, four meals per day, 28 selections, 12 unique recipes, 2,150 kcal and 150 g protein daily, 16 simulated initial requests and zero additional requests on repetition. Synthetic recipes and simulated transport, not a live weekly demonstration.
- Enabled native experimental Open WebUI memory. Fictional-profile tests demonstrated creation with explicit tool guidance, cross-chat retrieval, guided replacement preserving unchanged attributes, guided conflict resolution and manual deletion.
- Recorded evaluation report and automated test log. Regression checkpoints: 138 tests after ranked planning, 147 after caching, 148 after weekly integration testing.

### Changed
- Replaced first-match meal selection with ranked selection; introduced category and lexical ingredient screening to improve meal suitability.
- Compacted adapter outputs to reduce model context consumption while retaining validated portion nutrition and daily totals.
- Revised the canonical system prompt to require memory search before save/update, explicit authorization, replacement instead of conflicting duplicate profiles, preservation of unchanged attributes and confirmed tool success. No custom memory database or additional agent introduced.

### Fixed
- Portion reporting: instructed the model not to multiply already portion-adjusted values. Live single-day and three-day plans succeeded; the three-day response correctly reported 2,159.235 kcal and 141.855 g protein per day after the prompt correction.
- Updated the daily-limit regression test for cache behavior and added nine cache tests.

### Known limitations
- Live cross-day and weekly detail retrieval encountered upstream HTTP 429; reset time and exact quota responsible remain unconfirmed. Live search succeeded. The simulated weekly result does not establish live weekly performance.
- Some tool calls ended without written responses; root cause remains unconfirmed. An ordinary authorized memory save initially acknowledged storage without creating a record; explicit `add_memory` succeeded. A later automatic update retrieved the existing profile but did not complete replacement, and a follow-up encountered a rate limit. Automatic multi-tool continuation and written confirmation remain inconsistent.
- Account isolation remains untested. Manual memory deletion through Settings > Personalization > Manage does not delete chat history.
- Shared search-cache keys contain arbitrary query text; do not send identifiers or sensitive profile data in recipe searches. Absence of calculator caching does not guarantee absence of personal information in search caches.

## 2026-12-10

### Added
- Personalized calorie calculator with imperial default and metric support, four activity classifications (`sedentary`, `moderately-active`, `active`, `very-active`), injectable HTTPS transport and goal factors: cutting 0.85, lean bulking 1.05, bulking 1.10, maintenance/recomposition 1.0. Cutting respects provider restrictions and a conservative BMR floor. Browser API example: TDEE 3071, BMR 1780. Eleven simulated tests passed.
- Hybrid macro policy in `macro_targets.py`, integrated into `personalized_nutrition.py`: maintenance 20/50/30; resistance-training non-maintenance goals use 2.2 g/kg protein for cutting/recomposition or 2.0 g/kg for bulking/lean bulking, 25% fat and remaining calories as carbs. Other non-lifting goals use midpoint of API activity-specific protein range. Missing resistance-training input preserves calorie-only result and requests clarification. Validation and AMDR warnings added; clinical screening remains an agent responsibility. Twenty-one tests passed.
- Recipe search with validated query parameters, timeout, response size limit and explicit errors. Twelve new mocked tests; 33 total passed. Initial live Python request failed DNS resolution; user subsequently verified browser search and detail response shapes.
- Recipe details with fixed endpoint, slug validation, 15-second timeout, 2 MB response cap and normalization of ingredient objects and keyed nutrient rows. Preserve source fields and reject incomplete core nutrition. Ten new fixture tests passed.
- Recipe filtering with deterministic per-serving nutrient bounds, ingredient inclusion/exclusion screening and explicit rejection reasons. Conservative allergy policy flags aliases and withholds unverified recipes for allergy requests; lexical matching cannot certify suitability or cross-contact safety. Fourteen new tests; 57 total passed.
- Nutritional validation using Decimal arithmetic, serving-adjusted totals and inclusive explicit bounds without implicit tolerance. No bounds means totals only. Defensive limits: 100 servings per entry and 1,000 entries. Twelve new tests; 69 total passed.
- Bounded deterministic meal-plan generator: one recipe per named meal, default portions 0.5–2 in half-serving increments, 20,000 combinations, configurable budget, explicit bounds and no silent relaxation. Initial implementation returns first qualifying plan; allergy requests fail closed. Ten new tests; 79 total passed.
- Knowledge infrastructure: preserved original RAG survey and Lucidchart metadata, six curated knowledge documents, local crawler with per-directory indexes and SHA256 change detection. Crawler does not fetch URLs or extract PDFs; source review and synthesis remain development tasks. Six new tests; 85 total passed.
- Canonical `SystemPrompt.md` separate from coding-agent brief, grounded in approved nutrition policies and tool signatures. Consent before external calculator transmission and persistent storage, allergy fail-closed and clinical screening instructions. Initially prompt-only rules; runtime controls added later.
- `NutritionApp` facade and shared in-process transport, consent and clinical-exclusion attestations, bounded multi-day retrieval and request-local caching. Defaults: three candidates per meal query, seven days, provisional 20 requests/minute and 100 details/day; no redirects or automatic retries. These defaults are not independently verified provider quotas. Ten new integration tests; 95 total passed.
- Seven function schemas, restricted dispatch, structured errors, host-only consent flags and `jsonschema` dependency. Eleven new tests; 106 total passed.
- Session-local trusted recipe cache (15-minute expiry, 100 recipes) and exact-profile single-use confirmation. Processing tools accept trusted slugs instead of caller-supplied nutrition objects. Updated prompt and registry tests; 116 tests passed.
- Native Open WebUI adapter in `src/openwebui_adapter.py`: shared transport, user/chat keyed sessions, 15-minute idle expiry, 100-session cap. Eight mock tests and technical/plain-language documentation; 124 tests passed. Host callback and nested arguments required live version verification.

### Changed
- Selected independent MyPlate.food rather than an official USDA API, using recipe search, recipe details and calorie-needs endpoints.
- Approved on-demand retrieval and in-memory Python processing rather than a custom vector database to reduce infrastructure and avoid duplicating the recipe catalog. Retained single-agent design and three specialized processing tools.
- Selected native Open WebUI memory for authorized profile information rather than building a separate database. Required retrieval, update, deletion and account-isolation testing.
- Considered alternative macro policies and returned to the original hybrid policy; intermediate policies were not implemented.
- Kept six core tools in `tools/`; moved `nutrition_targets.py`, `macro_targets.py`, `tool_registry.py` and `runtime_safeguards.py` to `src/`, and `knowledge_crawler.py` to `scripts/`. Regression suite passed 116 tests with revised PYTHONPATH; no behavior change.
- Approved native Open WebUI integration and deferred FastAPI to avoid an additional service for the prototype. Prepared macOS setup; hosted model and live configuration were still pending at that checkpoint.

### Fixed
- Isolated a shared mutable test fixture exposed by the runtime safeguards regression; reran successfully (116 tests).

### Removed
- Removed the custom vector database from the proposed architecture before implementation; no implemented database was deleted.

## November–December 2026 — Initial development (exact dates not recorded)

### Added
- Initial conversational fitness and nutrition concept, competitive analysis of Cal AI, MyFitnessPal and Eat This Much, and initial system prompt defining role, audience, responsibilities, outputs and tool usage.
- Proposed single-agent architecture with virtually hosted LLM, Open WebUI, vector database and intended USDA MyPlate data source. Proposed recipe search, recipe details, personalized nutrition plan, recipe filtering, nutritional validation and meal-plan generation. API availability was not verified at this stage.

### Changed
- Narrowed the combined fitness and nutrition concept to personalized nutrition following customer discovery. Focused on college-aged adults (19–23), simplifying nutritional decisions through meal recommendations, recipes, ingredients and cooking instructions.
- Established the objective of a functioning prototype rather than a conceptual design alone.
