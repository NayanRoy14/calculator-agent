# Calculator Agent

A terminal-based multi-agent Python demo. A manager, developer, and tester agent collaborate on a user-supplied goal, either using a simulated workflow or an OpenAI/Gemini model.

## Requirements

- Python 3.10 or later
- An optional OpenAI or Gemini API key for live-model mode

Install dependencies:

```bash
pip install -r requirements.txt
```

## Run

```bash
python main.py
```

Without API credentials, the app runs in simulation mode. To enable a live provider, create a local `.env` file:

```env
OPENAI_API_KEY=your_key
# Optional: OPENAI_MODEL=gpt-4o-mini
```

Or use Gemini:

```env
GEMINI_API_KEY=your_key
# Optional: GEMINI_MODEL=gemini-1.5-flash
```

The `.env` file is intentionally excluded from Git so credentials are never committed.

## Project layout

- `main.py` — command-line entry point
- `orchestrator.py` — collaboration loop and terminal display
- `agent.py` — manager, developer, and tester agents
- `workspace_env.py` — constrained workspace file and script operations
- `calculator.py` / `test_calculator.py` — sample generated calculator and test harness
