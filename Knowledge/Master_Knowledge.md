# Master Project Knowledge

## Architecture

The application is a single-agent personalized nutrition chatbot built using Open WebUI 0.7.2, Python and the Groq-hosted openai/gpt-oss-120b model. It uses six core nutritional tools exposed through seven callable operations.

Recipe and nutritional information is retrieved directly from MyPlate.food rather than maintained in a custom vector database. Persistent user information is managed through native Open WebUI memory.

The architecture, component selection and design decisions are described in the [README](../README.md) and [technical documentation](../src/technical_overview.md).

## Nutrition and API

The application retrieves calorie estimates, recipe search results, ingredients, cooking instructions and nutritional information through three MyPlate.food API endpoints.

Python tools calculate personalized calorie and macronutrient targets, filter recipes, validate nutritional totals and generate meal plans within specified constraints. Nutritional calculations use retrieved source records rather than invented values.

Ingredient screening cannot guarantee allergen safety. Additional nutritional rules and API information are documented in [Nutrition Rules](Nutrition_Rules.md) and [MyPlate API](MyPlate_API.md).

## Recipe Retrieval and Meal Planning

Meal planning uses bounded, ranked search with a maximum of 20,000 combinations per day and three recipe candidates per query. Previous recipe selections influence ranking to encourage variety across multiple days.

Shared in-memory caches retain up to 256 recipe details for 24 hours and 128 recipe search responses for one hour. Caching reduces redundant API requests while maintaining expiration and rate-limit controls.

Failed retrievals and personal calorie calculations are not cached. Recipe search queries should not contain personal identifiers or sensitive information.

## Persistent Memory

Native Open WebUI memory supports authorized storage and retrieval of user profiles across conversations. Profile creation, cross-chat retrieval, guided replacement and manual deletion were demonstrated using fictional information.

The [system prompt](../SystemPrompt.md) requires explicit consent, retrieval of existing information before updates, preservation of unchanged profile attributes and confirmation of successful memory operations.

Automatic memory updates and multi-tool continuation remain inconsistent. Account isolation has not been independently verified.

## Research and Knowledge Management

The Knowledge directory contains supporting research and curated information used during development. Research informed the selection of a single-agent architecture, external API retrieval, deterministic nutritional tools and native persistent memory.

The knowledge crawler inventories local source materials and identifies changes. Research interpretation and knowledge synthesis require developer review rather than occurring automatically.

## Testing and Current Status

**The finalized application passed all 148 automated regression tests.**

Live demonstrations successfully produced personalized nutritional targets, recipe retrieval, single-day meal plans and three-day meal plans.

A simulated seven-day planning test produced:

- Seven validated days
- Four meals per day
- 28 total meal selections
- 12 unique recipes
- 2,150 calories per day
- 150 grams of protein per day
- 16 initial simulated API requests
- Zero additional requests when repeated

Live seven-day planning remains unverified because of external API rate limits. Occasional incomplete model responses and inconsistent automatic memory updates remain known limitations.

The final application, supporting documentation and development history are maintained in the GitHub repository. Refer to the [README](../README.md) and [CHANGELOG](../CHANGELOG.md) for setup instructions, design decisions and development history.
