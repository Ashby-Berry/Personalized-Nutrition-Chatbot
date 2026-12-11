# Application overview

The nutrition chatbot uses one hosted language model in Open WebUI to interpret requests and call six Python nutrition tools. MyPlate.food supplies recipe and calorie data; Python handles calculations rather than relying on model arithmetic.

| Tool | Purpose |
|---|---|
| Personalized nutrition | Estimates maintenance calories and adjusts calorie and macro targets to the user's goal. |
| Recipe search | Finds candidate recipes by keywords and available filters. |
| Recipe details | Retrieves ingredients, directions, serving size and per-serving nutrition. |
| Recipe filtering | Checks nutrient ranges and required or excluded ingredients. |
| Nutritional validation | Scales nutrition by serving quantity and checks combined totals against explicit bounds. |
| Meal plan generator | Selects recipes and portions within the requested limits using bounded ranked search. |

The application also exposes a multi-day planning operation that combines these tools for up to seven days. It prefers variety but cannot guarantee unique meals or optimal results. Recipe responses are temporarily cached to reduce repeated requests; personal calculator results are not cached.

Personal calculations require an adult profile and confirmation before external transmission. Ingredient matching cannot establish allergy safety, so unverified allergy recommendations are withheld. Native Open WebUI memory can retain authorized profile information across conversations, but automatic updates are not consistently reliable. The prototype is educational, not clinical advice. See the evaluation report for demonstrated capabilities and limitations.
