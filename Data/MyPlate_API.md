# MyPlate.food API — external data source

The prototype retrieves recipes and calorie estimates on demand rather than maintaining a local recipe corpus. MyPlate.food is an independent provider using USDA recipe data, not an official USDA API.

Documentation: https://myplate.food/api

Base URL: `https://myplate.food/api/v1`

| GET endpoint | Purpose |
| --- | --- |
| `/calculate/calorie-needs` | Personalized calorie estimates from user inputs, with consent. |
| `/recipes` | Recipe discovery by query and limit; returns results including slugs, calories and categories. |
| `/recipes/{slug}` | Detailed recipe record, including ingredients, directions, serving size and nutrition. |

Example search: `https://myplate.food/api/v1/recipes?q=chicken&limit=2`

Example detail: `https://myplate.food/api/v1/recipes/2-step-chicken`

The nutrition fields used by the application include `total_calories`, `protein`, `carbohydrates` and `total_fat`. Python validates and processes retrieved data to calculate targets, filter recipes and construct meal plans. Recipe responses are temporarily cached in memory; the Data directory is not a persistent recipe database.

All three endpoints were exercised during development. Live recipe-detail requests later encountered HTTP 429 rate limits; exact provider quotas and reset times remain unverified. Live weekly planning is therefore not verified. See the project evaluation report for test evidence.

No personal profiles, credentials or API keys belong in this directory. The Knowledge folder retains the earlier research note documenting initial API discovery.
