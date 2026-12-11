# Running the prototype on macOS

The tested configuration uses Python 3.11, Open WebUI 0.7.2 and Groq-hosted `openai/gpt-oss-120b`. No separate API server is required. Use fictional profiles for demonstrations.

From the project root:

```sh
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install "jsonschema>=4.18,<5" open-webui==0.7.2
export PYTHONPATH="$PWD/src:$PWD/tools:$PWD/scripts"
python -m unittest discover -s Tests -p 'test_*.py' -v
open-webui serve --host 127.0.0.1 --port 8080
```

1. Open http://127.0.0.1:8080 and create a local administrator account. Keep the server local and restrict signup.
2. Configure the Groq connection at `https://api.groq.com/openai/v1` with your own API key. Never commit credentials.
3. In Workspace > Tools, create Nutrition Engine and paste `src/openwebui_adapter.py`. Verify seven callable operations and that reserved host arguments are not exposed to the model.
4. In Workspace > Models, create Personalized Nutrition Chatbot using the hosted model, paste the root `SystemPrompt.md`, enable Nutrition Engine and select native function calling.
5. For memory demonstrations, enable experimental memory under Settings > Personalization. Use fictional profiles; account isolation is not verified.
6. Start a fresh conversation and test recipe retrieval, calorie calculation with confirmation, and meal planning. Verify actual tool results and written responses. Cancelled calculator confirmation must not transmit the profile.

Restart the server after changing imported Python modules. If imports fail, check the project root and PYTHONPATH. Do not bypass safeguards. Manual memory deletion is available through Settings > Personalization > Manage; it does not erase chat history. See the root CHANGELOG.md for testing history and known limitations.
