# System prompt overview

The root `SystemPrompt.md` is the actual runtime instruction set for the nutrition agent. The separate root `prompt.txt` directs the coding assistant during development.

The runtime instructions define the agent's role, supported requests and information it must collect. They guide selection of calculator, recipe retrieval, filtering, validation and planning tools. The model should use retrieved data and validated totals, distinguish recipe yield from selected servings, and avoid multiplying already scaled nutrition values.

The prompt requires confirmation before external calculator transmission and explicit authorization for persistent memory. It directs the model to search existing memories before storing or replacing a profile, preserve unchanged information, and report success only when a tool confirms it. It also specifies clinical exclusions, allergy limitations and transparent handling of unavailable data or incomplete searches.

These instructions guide model behavior but do not guarantee compliance. Backend safeguards enforce selected constraints independently. The evaluation report records the remaining conversational and memory limitations.
