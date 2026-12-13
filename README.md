# PresyoPH

**An AI-powered food price and market information assistant for Filipinos.**
DS314 Introduction to Generative AI - Final Project (built on the provided starter repository).

- **Primary SDG:** SDG 2 - Zero Hunger. 
- **Secondary:** SDG 1 - No Poverty.
- **Users:** Filipino consumers, households and students who want to understand food prices.
- **Problem:** Food price data is public but hard to read. PresyoPH answers plain-language questions by
  looking up real records, doing the calculations, and explaining the results.

GitHub:  |  Render app: 

## What PresyoPH can do

| Feature | How it works |
|---|---|
| Food price explorer | tool `get_food_price` |
| Market price comparator | tool `compare_market_prices` |
| Price trend analyzer | tool `analyze_price_trend` |
| Grocery basket estimator | tool `estimate_grocery_cost` |
| Market information | tool `get_market_information` |
| Affordability explanations | tool `search_documents` (RAG over WFP / FAO / PSA documents) |

It **cannot**: give live or today's prices, predict future prices, judge any household's poverty or budget,
give medical/nutrition/investment advice, or answer questions unrelated to Philippine food prices.

## Data sources (see `docs/` for details)

- **WFP - Philippines Food Prices** (HDX), source: Philippine Statistics Authority. License: CC BY-IGO.
  Files in `data/raw/` are the untouched originals. `python prepare_data.py` joins them on `market_id`
  into `data/prices.csv`.
- **Reference documents** in `knowledge/` (WFP, FAO, PSA). See `docs/DOCUMENT_DOWNLOADS.md`.
- `knowledge/PresyoPH_Data_Guide.md` is **self-written** by the team and labeled as such.

## Setup (Windows PowerShell)

Use Python 3.11 or 3.12. Open a terminal in the folder that contains `main.py`.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

1. Create a **new** key at https://aistudio.google.com/ and paste it into `.env` after `GEMINI_API_KEY=`.
2. Download the reference documents into `knowledge/` (see `docs/DOCUMENT_DOWNLOADS.md`).
3. Build the document index (needs the key):

```powershell
.\.venv\Scripts\python.exe build_index.py
```

4. Run the chatbot:

```powershell
.\.venv\Scripts\python.exe main.py
```

Open http://127.0.0.1:8000/. On macOS/Linux use `python3` and `.venv/bin/python`.

### Environment variables

| Name | Purpose |
|---|---|
| `GEMINI_API_KEY` | Your Gemini key (required) |
| `GEMINI_MODEL` | Chat model with tool calling (default `gemini-3.1-flash-lite`) |
| `EMBEDDING_MODEL` | Embedding model for document search (default `gemini-embedding-001`) |

## Tests

```powershell
.\.venv\Scripts\python.exe tests\test_tools.py       
.\.venv\Scripts\python.exe tests\test_workflow.py   
.\.venv\Scripts\python.exe tests\try_rag.py "What is food affordability?"   
```

Chat test cases and the presentation guide are in `docs/`.

## Project structure

```
main.py                  FastAPI server (starter, title changed)
prepare_data.py          joins the two WFP CSV files
build_index.py           builds the RAG index from knowledge/
agent/prompt.py          system prompt: role, rules, guardrails
agent/workflow.py        LangGraph loop: decide -> tool -> decide (starter; 8 steps; override guard)
agent/controller.py      asks Gemini what to do next (starter; output tokens raised)
agent/memory.py          last 10 messages per browser session (starter, unchanged)
tools/price_tools.py     the 5 data tools (pandas)
tools/retrieval.py       RAG: load, chunk, embed, index, search
tools/registry.py        tool descriptions and input checks
data/                    raw originals, joined prices.csv, markets.csv
knowledge/               reference documents + index.json
web/                     chat page (starter, rebranded)
docs/                    architecture, test cases, presentation guide, report draft
tests/                   offline tests
```

## Deploy on Render

1. Push the project to GitHub (`.env` is ignored; commit `knowledge/index.json` after building it).
2. Render > New > Web Service > your repo. Build: `pip install -r requirements.txt`.
   Start: `python -m uvicorn main:app --host 0.0.0.0 --port $PORT`.
3. Add environment variables `GEMINI_API_KEY` (and optionally `GEMINI_MODEL`, `EMBEDDING_MODEL`).
4. Test one price question and one document question on the live link before presenting.

## Known limitations

- Prices are monthly historical records (latest: October 2026), not live prices.
- Since May 2020 most "markets" are provinces, not individual public markets.
- Wholesale and Farm Gate prices exist only before mid-2020.
- Long trends (before 2020) exist only for a few markets (Metro Manila, Davao City, Zamboanga City, and a few discontinued city markets).
- Eggs and cooking oil are not per-kilogram, so they cannot be added to a basket.
- Not every food has a record in every market (for example yellow maize/corn).
- Memory holds the last 10 messages and resets on server restart.
- Free-tier Gemini quota can run out during heavy use.
- Before handing over, the data tools, agent loop and web server were tested offline. The live Gemini chat and
  embedding calls were not tested end to end; run the checklist in docs/PRESENTATION_GUIDE.md before presenting.

## Credits and contributions

Data: World Food Programme, Philippine Statistics Authority, Humanitarian Data Exchange.
Starter repository: DS314 course. 

## Who did what

| Member | Work |
|---|---|
| Karylle Lynn Dellosa | Finding and preparing the datasets, setting up the GitHub repository and initial project structure, `prepare_data.py`, `build_index.py`, `price_tools.py`, `retrieval.py`, `test_tools.py`, and knowledge document preparation. |
| Carmel Mariane Hayag | `main.py`, `requirements.txt`, `.env.example`, `agent/prompt.py`, `agent/workflow.py`, `agent/controller.py`, `agent/memory.py`, `tools/registry.py`, frontend development (`web/`), `test_workflow.py`, `try_rag.py`, and `README.md`. |
| Both Members | Testing and validation, system integration, documentation, deployment, and final presentation. |