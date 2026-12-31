# Demo script (about 3 minutes)

Before you start, run `ollama run gemma3:4b "hi"` so the model is loaded, then `python -m streamlit run app.py`.

1. **Introduce it (20 s).** "This tool explains why a test failed. It gets its evidence over MCP and runs the model locally. All the data is synthetic."
2. **Checkout failure (60 s).** Select **Checkout pool timeout** and click **Investigate failure**. The recorded run took about 35 seconds. While it runs, explain that the app has started an MCP server and is calling its tools.
3. **Show the grounding (30 s).** Point to the log lines under each cause. Open **Full log** and match a reference such as `L6`.
4. **Show MCP (20 s).** Open **MCP tool calls** to see each call and its duration.
5. **Login failure (40 s).** Repeat with **Login stale element** and compare the fixes.
6. **Close (10 s).** Run `python -m pytest -v`. One test asks the server for files such as `../../README.md` and confirms that they are refused.
