# OWNSTYLE

> Tell it about yourself, get outfits cut to fit. **v1.0.0**

OWNSTYLE is a small full-stack app that recommends outfits. The user fills in a simple HTML/CSS form
(age, gender, height, occasion, season, ...). The data is sent as JSON to a **FastAPI** backend, which
passes it to a **large language model** together with a carefully written system prompt. The model
answers in JSON (style name, outfits with top / bottom / outerwear / footwear / accessories, tips),
the backend validates it, stores it in **SQLite**, and the UI renders it.

**Stack:** Python 3.10+, FastAPI, Pydantic v2, SQLite, plain HTML/CSS/JavaScript (no frontend framework).

## Features

- Three interchangeable LLM backends behind one interface, selected with a single env variable:

  | `LLM_PROVIDER` | What it does |
  | --- | --- |
  | `mock` | Built-in rule-based stylist. No key, no model, works offline. Great for demos and tests. |
  | `api` | Any OpenAI-compatible chat API: OpenAI, OpenRouter, Groq, Together, Ollama, LM Studio, vLLM... |
  | `local` | A `.gguf` model file placed inside the project, run in-process via `llama-cpp-python`. |

- Structured JSON in, structured JSON out, validated with Pydantic.
- Robust output handling: tolerates code fences and surrounding text, normalizes sloppy fields
  (`null`, bare strings), and retries once with a repair prompt if the JSON is invalid.
- Prompt-injection hardening: user text is passed as data, control characters are stripped, and the
  system prompt instructs the model to ignore instructions inside profile fields.
- Recommendation history stored in SQLite (`GET /api/history`).
- Responsive, accessible UI. Model output is rendered with `textContent` (no HTML injection).
- 25 automated tests (no network or model needed).

## Project structure

```
ownstyle/
├── app/
│   ├── main.py            # FastAPI app, serves the UI and mounts the API
│   ├── Schema/            # Pydantic models: UserProfile (input), StyleRecommendation (LLM output)
│   ├── Core/              # settings (.env), SQLite persistence, shared exceptions
│   ├── Frontend/          # index.html, styles.css, app.js
│   ├── Api/               # HTTP routes (/api/recommend, /api/options, /api/history, /api/health)
│   └── Llm/               # provider interface, prompts, parser, retry service
│       ├── base.py            # BaseLLMProvider
│       ├── api_provider.py    # OpenAI-compatible HTTP provider
│       ├── local_provider.py  # GGUF file provider
│       ├── mock_provider.py   # offline rule-based provider
│       ├── prompts.py         # system prompt + user JSON payload
│       ├── parser.py          # JSON extraction + validation
│       └── service.py         # StyleService: prompt -> provider -> validated result
├── models/                # drop your .gguf file here (git-ignored)
├── data/                  # SQLite database is created here (git-ignored)
├── tests/
├── run.py
└── requirements*.txt
```

## Quick start

```bash
git clone <your-repo-url> ownstyle && cd ownstyle
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env        # defaults to LLM_PROVIDER=mock, so it works immediately
python run.py
```

Open <http://127.0.0.1:8000>. Interactive API docs are at <http://127.0.0.1:8000/docs>.

### Use a hosted LLM (`api`)

In `.env`:

```env
LLM_PROVIDER=api
LLM_API_BASE_URL=https://api.openai.com/v1
LLM_API_KEY=sk-...
LLM_API_MODEL=gpt-4o-mini
```

For a fully local server such as Ollama use `LLM_API_BASE_URL=http://localhost:11434/v1`, any
non-empty `LLM_API_KEY`, and your model name. If a provider rejects JSON mode, set
`LLM_API_JSON_MODE=false`; the parser still extracts the JSON.

### Use a model file inside the project (`local`)

```bash
pip install -r requirements-local.txt      # needs a C/C++ toolchain on some systems
# put a chat-tuned GGUF model at models/model.gguf (or set LLM_LOCAL_MODEL_PATH)
```

```env
LLM_PROVIDER=local
```

The model is loaded once per process and reused. Small models may need the retry step more often.

## API

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/api/recommend` | Body: a `UserProfile`. Returns the recommendation and stores it. |
| `GET` | `/api/history?limit=10` | Latest stored recommendations, newest first. |
| `GET` | `/api/options` | Allowed values for the form dropdowns. |
| `GET` | `/api/health` | Status, version and active provider. |

Example request:

```bash
curl -X POST http://127.0.0.1:8000/api/recommend \
  -H "Content-Type: application/json" \
  -d '{"age": 27, "gender": "female", "height_cm": 168, "occasion": "work",
       "season": "autumn", "style_preference": "smart_casual",
       "favorite_colors": ["olive", "cream"]}'
```

Example response (shortened):

```json
{
  "id": 1,
  "created_at": "2026-11-28T09:00:00+00:00",
  "provider": "mock",
  "recommendation": {
    "style_name": "Smart Casual",
    "summary": "Polished yet relaxed...",
    "outfits": [
      {
        "title": "Signature Look",
        "top": "Oxford button-down shirt",
        "bottom": "Slim-fit chinos",
        "outerwear": "Light bomber jacket",
        "footwear": "Clean leather sneakers",
        "accessories": ["Leather-strap watch", "Woven belt"],
        "colors": ["olive", "navy", "stone"],
        "why_it_works": "..."
      }
    ],
    "tips": ["Mix textures (wool, suede, denim) to make a simple palette feel rich."]
  }
}
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Extending OWNSTYLE

- **New LLM backend:** subclass `BaseLLMProvider` in `app/Llm/`, implement `complete()`, and register it
  in `app/Llm/factory.py` and the `llm_provider` setting.
- **New profile question:** add the field to `UserProfile` (`app/Schema/profile.py`), add a form input
  in `app/Frontend/index.html` and read it in `app.js`. The prompt picks it up automatically.
- **Changing the stylist's behaviour:** edit the system prompt in `app/Llm/prompts.py`.

### Roadmap ideas

- Users and saved wardrobes (auth, per-user history)
- Product links and images for each garment
- Weather-aware suggestions
- Streaming responses, multi-language output, Docker image and CI

## License

MIT. See [LICENSE](LICENSE).
