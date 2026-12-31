# MCP-Powered AI Test Failure Investigator

[![CI](https://github.com/tahreemfatimaTF/MCP-AI-Test-Failure-Investigator/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/tahreemfatimaTF/MCP-AI-Test-Failure-Investigator/actions/workflows/ci.yml)

Pick a failing test and get its likely causes, the log lines that support them, and recommended fixes. Evidence is retrieved through the Model Context Protocol (MCP) and analysed by a local model, so nothing leaves your machine. All logs are synthetic.

## How it works

1. The dashboard (`app.py`) calls the MCP client in `investigator.py`.
2. The client starts `mcp_server.py` over stdio and calls its tools.
3. The retrieved log and articles go to `gemma3:4b` in Ollama, which must return JSON that cites them by reference id.
4. Citations that were not retrieved are removed. A cause with no valid citation is dropped.

| MCP tool | Purpose |
| --- | --- |
| `list_failure_logs` | List the available log ids |
| `get_failure_log` | Return one log as numbered lines |
| `search_knowledge_base` | Rank troubleshooting articles by keyword overlap |

The client always calls the log tool and then the search tool. The model does not choose tools itself.

## Run it

You need Python 3.13 and [Ollama](https://ollama.com).

```bash
ollama pull gemma3:4b
python -m venv .venv
.venv\Scripts\activate          # macOS or Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m streamlit run app.py
```

Open http://127.0.0.1:8531. Start Streamlit from the project folder so that it picks up the localhost setting.

```bash
python -m pytest -v             # offline tests, Ollama not needed
python scripts/run_live.py      # two live scenarios, Ollama needed
python scripts/scan.py          # secret and personal data scan
```

## Recorded results

Live runs with `gemma3:4b` on a Windows 11 machine. The full output is in [results/live_results.json](results/live_results.json).

| Scenario | Top cause from the model | Evidence retrieval | Model | Total |
| --- | --- | --- | --- | --- |
| `checkout_pool_timeout` | Database connection pool exhaustion | 1.47 s | 33.08 s | 34.55 s |
| `login_stale_element` | StaleElementReferenceException | 1.28 s | 26.71 s | 27.99 s |

Neither run produced a citation that had to be removed. Your timings will depend on your hardware.

There are 10 offline tests. They use the real MCP server in a subprocess and replace only the model.

## Security

- The server is read-only. Callers pass a log id, never a path, and only three listed files can be opened.
- Streamlit listens on `127.0.0.1` only.
- `scripts/scan.py` checks files and commit history for secrets, email addresses, user paths and internal URLs. It also rejects traces, screenshots, MCP client configuration and logs that are not marked synthetic. CI runs it on every push.
- To check for private terms such as an organisation name, list them in an untracked `.scan-denylist` file.

## Limitations

- Citation checks confirm that the evidence exists, not that the model interpreted it correctly.
- The model's confidence label is its own estimate.
- Search uses keywords and a six-article knowledge base.

See [DEMO.md](DEMO.md) for a short demo script.
