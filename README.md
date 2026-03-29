# AI Job Research Agent

Dette projekt kører i CMD/PowerShell og laver nu:

- samarbejdende søgning i flere trin
- en planlægnings-agent som laver 3 forskellige søgninger
- en research-agent som henter resultater fra Tavily
- en analyse-agent som finder mønstre
- en skrive-agent som laver den færdige rapport
- automatisk fil-output
  - én rapportfil med det genererede indhold
  - én debug-fil med queries, batches og intern log

## Projektstruktur

```text
job_research_agent/
├── .env.example
├── main.py
├── README.md
├── requirements.txt
└── src/
    └── job_research_agent/
        ├── __init__.py
        ├── cli.py
        ├── config.py
        ├── graph.py
        ├── nodes.py
        └── state.py
```

## Installation

```cmd
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Redigér derefter `.env`:

```env
TAVILY_API_KEY=tvly-...
GOOGLE_API_KEY=din_gemini_key
GEMINI_MODEL=gemini-2.5-flash
TAVILY_MAX_RESULTS=5
OUTPUT_DIR=outputs
```

## Kør projektet i CMD

Fra projektmappen:

```cmd
set PYTHONPATH=src
python main.py python_jobs_odense "Find Python eller data analyst jobs i Odense, gerne junior eller entry-level"
```

Det laver fx:

```text
outputs/
├── python_jobs_odense.md
└── python_jobs_odense_debug.json
```

## Hvad de forskellige agents gør

1. `plan_searches`
   - laver 3 forskellige søgninger så de ikke bare gentager det samme
2. `search_web`
   - kører Tavily for hver søgning og fjerner dubletter
3. `summarize_results`
   - analyserer hvad der går igen i resultaterne
4. `generate_answer`
   - skriver den endelige rapport
5. `save_outputs`
   - gemmer rapport og debug info til filer

## Eksempel

```cmd
set PYTHONPATH=src
python main.py copenhagen_fullstack "Fullstack udvikler jobs i København med Python, React og gerne remote muligheder"
```

## Typiske fejl

### `Missing required environment variables`
Du mangler `TAVILY_API_KEY` eller `GOOGLE_API_KEY` i `.env`.

### `ModuleNotFoundError: No module named 'job_research_agent'`
Du har ikke sat `PYTHONPATH=src` før du kørte projektet.

### Ingen filer bliver lavet
Tjek at programmet blev kørt helt færdigt, og at `OUTPUT_DIR` findes eller kan oprettes.
