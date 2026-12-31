"""Streamlit dashboard for the test failure investigator."""
import requests
import streamlit as st

from investigator import MODEL, evidence_index, investigate, list_logs

st.set_page_config(page_title="AI Test Failure Investigator", page_icon="🔎", layout="wide")
st.title("AI Test Failure Investigator")
st.caption(f"Evidence retrieved over the Model Context Protocol, analysed locally by {MODEL}. All data is synthetic.")


@st.cache_data
def available_logs() -> list[str]:
    return list_logs()


with st.sidebar:
    st.header("Investigation")
    log_id = st.selectbox("Failure log", available_logs(), format_func=lambda s: s.replace("_", " ").capitalize())
    run = st.button("Investigate failure", type="primary", width="stretch")
    st.caption("The server only opens allowlisted synthetic files.")

if run:
    st.session_state.pop("report", None)
    try:
        with st.spinner("Retrieving evidence and analysing the failure..."):
            st.session_state.report = investigate(log_id)
    except requests.RequestException:
        st.error(f"Ollama did not respond. Start it and check that {MODEL} is installed, then try again.")
    except (ValueError, KeyError) as exc:
        st.error(f"The analysis could not be completed: {exc}")

report = st.session_state.get("report")
if not report:
    st.info("Choose a failure log and select **Investigate failure**.")
    st.stop()

analysis, evidence, timing = report["analysis"], report["evidence"], report["timing"]
index = evidence_index(evidence)

st.subheader(report["log_id"].replace("_", " ").capitalize())
for col, (label, value) in zip(st.columns(4), [
    ("Evidence retrieval", f"{timing['mcp_seconds']} s"), ("Model analysis", f"{timing['llm_seconds']} s"),
    ("Total time", f"{timing['total_seconds']} s"), ("Articles matched", len(evidence["articles"]))]):
    col.metric(label, value, border=True)
st.markdown("#### Summary")
st.text(analysis["summary"])

left, right = st.columns([3, 2], gap="large")
with left:
    st.markdown("#### Likely causes and evidence")
    for cause in analysis["likely_causes"]:
        with st.container(border=True):
            st.text(cause["cause"])
            st.caption(f"Model confidence: {cause['confidence']}")
            st.code("\n".join(f"{r}: {index[r]}" for r in cause["evidence_refs"]), language=None, wrap_lines=True)
with right:
    st.markdown("#### Recommended fixes")
    with st.container(border=True):
        for number, fix in enumerate(analysis["recommended_fixes"], 1):
            st.text(f"{number}. {fix}")
    st.caption("Model output can be wrong. Check the cited evidence before acting on it.")

if analysis["rejected_refs"]:
    st.warning("Citations removed because they were not retrieved: " + ", ".join(analysis["rejected_refs"]))
with st.expander("Full log"):
    st.code("\n".join(f"{line['ref']}: {line['text']}" for line in evidence["lines"]), language=None)
with st.expander("Matched troubleshooting articles"):
    st.dataframe(evidence["articles"], hide_index=True)
with st.expander("MCP tool calls"):
    st.dataframe(evidence["trace"], hide_index=True)
