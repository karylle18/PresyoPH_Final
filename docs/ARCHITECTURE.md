# PresyoPH architecture and workflow

```mermaid
flowchart TD
    U[User message in browser] --> API[FastAPI /api/chat]
    API --> G{Override phrase?}
    G -- yes --> R1[Fixed refusal reply]
    G -- no --> D[LangGraph: decide<br/>Gemini sees system prompt, last 10 messages, tool results so far]
    M[(Memory: last 10 messages per browser session)] --> D
    D -- needs data --> T[Run ONE tool]
    T --> P[price_tools.py: pandas on data/prices.csv]
    T --> V[retrieval.py: embeddings + cosine search on knowledge/index.json]
    P --> D
    V --> D
    D -- enough information --> A[Final answer, with dates, units and sources]
    A --> M
    A --> UI[Chat page shows answer and tools used]
```

## How a message is processed

1. The browser sends the message to `main.py`. The session cookie finds that visitor's memory (last 10 messages).
2. `agent/workflow.py` checks for obvious override phrases ("ignore previous instructions"). If found, it replies
   with a fixed message and never calls Gemini.
3. Otherwise the graph loop starts. In the **decide** step, Gemini receives the system prompt, the history, the
   question and any tool results gathered so far, and either picks one tool or writes the final answer.
4. The **tool** step validates the inputs (Pydantic), runs the Python function and adds the result to the
   observations. The loop returns to **decide**. It stops when Gemini answers or after 8 decisions.
5. The answer is saved to memory and sent to the browser together with the names of the tools used.

## Which source answers what

| Question type | Source | Who does the work |
|---|---|---|
| Prices, comparisons, trends, baskets, markets | `data/prices.csv`, `data/markets.csv` | Python/pandas calculates; Gemini only explains |
| Meaning of food security, affordability, inflation | `knowledge/` documents | Retrieval finds passages; Gemini summarizes and cites them |
| Greetings, out-of-scope, override attempts | System prompt / fixed guardrail | Gemini or the guard |

## RAG steps (tools/retrieval.py)

Load documents (pypdf, per page) -> split into 150-word chunks with 30 words overlap -> embed each chunk with
Gemini embeddings -> save in `knowledge/index.json` -> embed the question -> cosine similarity -> return the top 3
passages above a minimum score, with source name and page.

## Guardrails

- Tools compute every number; the prompt forbids numbers from memory.
- Tools return `no_data`, `not_found`, `ambiguous`, `choose_market` or `need_location` instead of guessing.
- Tools only compare the same commodity, unit, price type and month.
- Every price result carries a note that the data are historical.
- Out-of-scope requests and override attempts are declined (prompt + `OVERRIDE_PHRASES`).
