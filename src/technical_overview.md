# Developer overview

## Integration

`openwebui_adapter.py` exposes seven native operations: calculate, search_recipes, recipe_details, filter_recipes, validate_nutrition, generate_plan and plan_days. It loads `NutritionApp` and `ToolRegistry` using the project PYTHONPATH. The root `SystemPrompt.md` is the runtime instruction source. Do not merge untrusted retrieved content into it.

`nutrition_app.py` coordinates retrieval and planning through a shared transport. Multi-day planning accepts up to seven days and eight named meals per day, retrieves up to three category-filtered candidates per query and uses prior recipe usage as a soft ranking preference. `tool_registry.py` validates arguments against JSON schemas, rejects unknown fields and returns structured success or error results. `runtime_safeguards.py` retains trusted recipe records and single-use exact-profile approvals for 900 seconds; processing operations accept retrieved slugs rather than model-supplied nutrition. The adapter binds sessions to host user/chat identity, caps sessions at 100 and serializes calls. Host confirmation must return literal True following an affirmative action. Do not expose host consent flags to the model. Live account isolation remains unverified.

## Nutrition tools

- `tools/personalized_nutrition.py` retrieves maintenance estimates; `nutrition_targets.py` applies goal adjustments and calorie floors. `macro_targets.py` implements the hybrid macro policy: maintenance 20/50/30 protein/carbohydrate/fat; resistance-training nonmaintenance protein 2.2 g/kg for cutting/recomposition or 2.0 g/kg for bulking, fat 25% and residual carbohydrates; nonlifting nonmaintenance uses the API protein-range midpoint. Invalid or unsafe targets are withheld.
- `tools/recipe_search.py` retrieves candidate results; `tools/recipe_details.py` normalizes full records and validates nutrient units, identity and required fields. Fixed HTTPS endpoints, timeouts and response-size limits constrain retrieval.
- `tools/recipe_filtering.py` checks inclusive per-serving bounds and lexical ingredient constraints. Allergy requests fail closed. `tools/nutritional_validation.py` uses Decimal arithmetic for serving scaling and inclusive totals; no implicit tolerance is applied.
- `tools/meal_plan_generator.py` searches recipe/portion combinations using explicit bounds and a default 20,000-combination budget. Default portions are 0.5, 1, 1.5 and 2 servings. Ranking considers repetition, prior-day use, calorie distribution, portions and target precision. It reports incomplete searches and never silently relaxes bounds. Adapter portion_nutrition is already scaled.

## Transport and privacy

Shared process-local LRU caches hold 256 detail responses for 24 hours and 128 search responses for one hour. Cache hits bypass network accounting; misses obey provisional local limits of 20 requests/minute and 100 detail requests/day. HTTP 429 triggers a 60-second cooldown, not automatic retries. Provider quota/reset is unconfirmed. Cache entries are copied and expire; concurrent misses may duplicate retrieval. No failed responses or personal calculator results are cached. Search keys may retain arbitrary query text; exclude personal identifiers. Persistent profile storage uses native Open WebUI memory, not a custom database. Consent for external calculation is distinct from memory consent and hosted-model processing.

## Maintenance and testing

Run `PYTHONPATH=src:tools:scripts python -m unittest discover -s Tests -p 'test_*.py' -v` from the root. Mock tests do not establish live host behavior, model compliance or privacy isolation. See the root CHANGELOG.md for testing history. During development run `python scripts/knowledge_crawler.py Knowledge` to inventory changes, then review sources and update knowledge summaries manually; it does not transcribe audio or automatically synthesize documents.
