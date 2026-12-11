# Personalized Nutrition Chatbot

Ashby Berry | RHET 350 | Hampden-Sydney College

## 1. Why this is needed

College students beginning to make their own dietary decisions often know their fitness goals but struggle to translate them into meals. Determining calorie and macronutrient needs, finding recipes, and adjusting portions to meet those needs takes time and nutritional knowledge. Food trackers such as Cal AI and MyFitnessPal help users monitor consumption, while meal planners such as Eat This Much help organize meals. My project focuses on connecting nutritional targets, recipe discovery and preparation instructions in a single conversation, reducing the work of moving between calculators, trackers and recipe searches.

### What it is

A conversational nutrition assistant designed primarily for college-aged adults. Users can request personalized calorie and macro targets, individual recipes, ingredients, cooking instructions and daily or weekly meal plans. The original proposal included exercise programming; narrowing the scope lets the prototype concentrate on nutritional accuracy rather than solving two distinct problems.

**Status (2026-12-11): working prototype.** Live nutritional calculations, recipe retrieval and single-day and three-day meal planning have been demonstrated. The recorded automated suite passed 148 tests, including a simulated seven-day planning test. Persistent profile storage and retrieval work with explicit guidance, but automatic updates remain inconsistent. Live weekly planning remains unverified because of provider rate limits. See [CHANGELOG.md](CHANGELOG.md).

## 2. How the solution is designed

![System architecture](IMG/stack-diagram-revised.png)

1. **Ask.** The user submits a request in Open WebUI.
2. **Personalize.** The model interprets the request, gathers missing information and retrieves authorized profile information when appropriate. Sending personal calculator inputs to the external nutrition service requires confirmation.
3. **Retrieve.** The agent calls Python tools that access three MyPlate.food API endpoints: `/calculate/calorie-needs`, `/recipes` and `/recipes/{slug}`. They provide calorie estimates, recipe search results and detailed recipe information respectively. MyPlate.food is an independent service, not an official USDA API.
4. **Process and validate.** Python calculates nutritional targets, filters recipes, adjusts nutrition for portions and searches for meal combinations that meet explicit bounds. Temporary caches reuse recipe responses.
5. **Answer.** The model presents the retrieved and calculated results in plain language, including relevant limitations.
6. **Remember.** When authorized, native Open WebUI memory tools can store or update profile information for future conversations. Successful storage must be confirmed by the tool, not merely asserted by the model.

**Stack:** Open WebUI · Groq-hosted `openai/gpt-oss-120b` · Python · MyPlate.food API · native Open WebUI memory.

### Why these pieces

- **One tool-calling agent rather than multiple agents or fine-tuning.** The tasks share the same user context and can be handled by specialized functions. One agent avoids coordination and training overhead, but still depends on the model selecting and completing the right tool calls.
- **Open WebUI rather than a custom frontend.** Its existing chat interface, native function calling and memory let development focus on nutrition. The trade-off is dependence on the host's behavior and configuration.
- **A hosted model rather than local inference.** Groq makes a large model available without the hardware needed to run it locally. Requests leave the computer, and provider availability and rate limits constrain the prototype.
- **A dedicated system prompt rather than relying on default model behavior.** Explicit instructions define the agent's role, tool selection, consent and reporting rules. They can be revised without retraining, but cannot guarantee compliance.
- **API retrieval rather than a local recipe corpus or model-generated recipes.** Structured recipe records provide ingredients, directions and per-serving nutrition without maintaining a separate catalog or embedding index. The trade-off is dependence on external data quality and availability.
- **Python rather than model arithmetic.** Deterministic calculations and validation can be tested independently. Invalid inputs and provider failures produce explicit errors; bounded planning reports incomplete searches instead of promising an optimal result. Correct tool output does not guarantee correct model reporting.
- **Native memory rather than a custom profile database.** The host already provides persistent memory across chats. This avoids another storage system, but limits control over memory behavior; account isolation remains untested.
- **Temporary caching rather than repeated retrieval.** Bounded in-memory caches reduce redundant recipe requests and help with rate limits. They expire, are lost on restart and cannot eliminate provider failures. Search keys can retain query text temporarily.

## 3. How the project is organized

| File or directory | Contents |
| --- | --- |
| `.gitignore` | Excludes credentials, local environments and generated files from version control. |
| `README.md` | Project overview, design reasoning and instructions. |
| `CHANGELOG.md` | Development history and decisions. |
| `prompt.txt` | Coding-agent brief and working rules. |
| `SystemPrompt.md` | Canonical runtime instructions for the nutrition agent. |
| `IMG/` | Original and revised stack diagrams. |
| `Docs/` | Plain-language explanations and setup instructions. |
| `src/` | Application integration, registry, safeguards, Open WebUI adapter and developer documentation. |
| `tools/` | Six core nutrition tools for calculation, retrieval, filtering, validation and planning. |
| `scripts/` | Knowledge inventory and maintenance scripts. |
| `Knowledge/` | Research, architecture notes and curated project knowledge. |
| `Data/` | MyPlate.food API documentation; live recipes are retrieved from the API rather than a local corpus. |
| `Tests/` | Automated Python tests. |

## 4. Setup

The prototype was tested on macOS with Python 3.11 and Open WebUI 0.7.2. Live use requires internet access, a Groq account and API key, and access to MyPlate.food.

From the project root:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install "jsonschema>=4.18,<5" open-webui==0.7.2
export PYTHONPATH="$PWD/src:$PWD/tools:$PWD/scripts"
```

Start Open WebUI using the command below, then configure it once:

1. Create a local administrator account and configure the Groq connection using `https://api.groq.com/openai/v1` and your own API key.
2. Under Workspace > Tools, create Nutrition Engine using `src/openwebui_adapter.py`.
3. Under Workspace > Models, create Personalized Nutrition Chatbot using `openai/gpt-oss-120b`, paste `SystemPrompt.md` into its system prompt field, enable Nutrition Engine and select native function calling.
4. For memory demonstrations, enable experimental memory in Settings > Personalization. Use fictional profiles until privacy and account isolation have been verified.

Keep credentials out of the repository. See [Open WebUI setup](Docs/openwebui_setup.md) for additional details.

## 5. Running the prototype

From the activated environment in the project root:

```bash
PYTHONPATH="$PWD/src:$PWD/tools:$PWD/scripts" open-webui serve --host 127.0.0.1 --port 8080
```

Open http://localhost:8080, select Personalized Nutrition Chatbot and start a conversation. Ctrl-C stops the server.

Example requests:

- What information do you need to calculate my maintenance calories and macros?
- Find a chicken and rice recipe and show its ingredients and cooking directions.
- Create a daily meal plan with 2,000–2,300 calories and 140–180 grams of protein. I prefer eggs, chicken, beef and yogurt and have no allergies.

### Changing and testing the agent

Edit `SystemPrompt.md`, copy the revised instructions into the custom model's system prompt field, save and start a fresh chat. Repeat the same request and compare the actual tool calls, numerical results and written response. A successful tool call alone does not establish a successful conversational response.

Run the automated code tests without live API calls:

```bash
PYTHONPATH=src:tools:scripts python -m unittest discover -s Tests -p 'test_*.py' -v
```

The recorded suite passed 148 tests. The simulated weekly fixture produced seven validated days, four meals per day, with no additional simulated requests when the plan was repeated. This is evidence of backend behavior, not a live model evaluation. See [CHANGELOG.md](CHANGELOG.md) for development and testing history.

## 6. Known limits

- Live recipe-detail requests encountered HTTP 429 rate limits. Live seven-day planning remains unverified, despite successful simulated weekly planning.
- The model occasionally stops after a successful tool call without a written response. The cause remains unconfirmed. Earlier meal-plan responses also multiplied already adjusted nutrition values; prompt revisions improved reporting in subsequent demonstrations but cannot guarantee correctness.
- Native memory creation, cross-chat retrieval, guided replacement and manual deletion were demonstrated. Automatic storage and replacement remain inconsistent, and account isolation is untested. Manual memory deletion does not delete chat history.
- Meal planning uses bounded, ranked search. It does not guarantee optimality, unique meals or complete micronutrient adequacy.
- Nutritional estimates are approximate. Ingredient screening cannot establish allergen safety. This educational prototype is not a substitute for clinical nutrition advice.
- Hosted model requests leave the computer; authorized calculator inputs go to MyPlate.food. Shared recipe search caches can temporarily retain query text. Avoid identifiers and sensitive information in recipe searches and use fictional profiles for demonstrations.

### Documentation and conventions

Plain-language guides: [application overview](Docs/application_overview.md), [setup](Docs/openwebui_setup.md) and [system prompt](Docs/system_prompt.md).

Developer documentation: [technical overview](src/technical_overview.md). Data source: [MyPlate API](Data/MyPlate_API.md).

The coding-agent brief directs development: application code in `src/`, nutrition tools in `tools/`, tests in `Tests/`, plain-language documentation in `Docs/` and technical documentation in `src/`. Record changes in the changelog, test new features and consult the project owner before major design changes outside the approved architecture.

**AI acknowledgment:** ChatGPT assisted with architecture refinement, Python implementation, testing, troubleshooting and documentation. I directed the project scope and design decisions and participated in local implementation and verification.
