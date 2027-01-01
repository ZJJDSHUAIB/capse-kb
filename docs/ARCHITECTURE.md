# Architecture

CAPSE-KB turns nine public quarterly airport-satisfaction reports into a
question-answering agent. Answers come from SQLite or retrieved report
pages, and every successful answer carries a source.

## Layers

```
CSV / JSONL  →  build_db.py + build_search.py  →  data/processed/capse.db
                                                      │
                      route.py  (SQL / search / refuse / undecided)
                                                      │
                      ask.py    (orchestrator)
                         ├─ ask_sql.py       table answers, refusal gates
                         ├─ ask_search.py    keyword retrieval
                         └─ ask_generate.py  optional LLM wording + audits
                                                      │
                      agent.py  (tools, memory, planner)
                         ├─ chat.py
                         ├─ serve.py      stdlib HTTP, per-browser session
                         └─ serve_api.py  optional FastAPI对照
```

`tools/ask.py` remains the public import and CLI surface. The three
`ask_*.py` modules are the extracted layers; existing callers still use
`from ask import ...`.

## Shared runtime

| Module | Role |
|---|---|
| `tools/paths.py` | Repository and data paths, independent of cwd |
| `tools/config.py` | `.env` loading and LLM settings |
| `tools/db.py` | SQLite connections with foreign keys enabled |
| `tools/llm.py` | Stdlib HTTP client for the chat model |
| `tools/bootstrap.py` | `sys.path` and UTF-8 stdout for new scripts |

Feature flags (`USE_MERGE`, `USE_GEN`, `USE_RETRY`, `USE_说人话`) stay on
the `ask` module because evaluation scripts set them there.

## Data contracts

- Structured tables are rebuilt from `data/processed/capse_*.csv`.
- Narrative chunks come from `data/processed/capse_chunks.jsonl`.
- `capse.db` and vector files are derived and gitignored.
- Answer objects keep the fields `问题 / 去向 / 答案 / 来源 / 标注 / 备注 / 警告`.

## How to verify

```bash
pip install -r requirements.txt
pip install pytest ruff mypy
python tools/build_db.py
python tools/build_search.py
pytest
ruff check tools tests
mypy
```

The default test suite does not call the LLM. Full evaluation still uses
`python tools/score_eval.py` and needs `CAPSE_LLM_KEY`.
