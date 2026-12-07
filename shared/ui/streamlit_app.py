"""
streamlit_app.py — Wayhop AI Agent  Streamlit web chat

Run from the repository root:
    streamlit run shared/ui/streamlit_app.py
"""

import uuid
import sys
import os

import streamlit as st

# Streamlit runs this file as a script: put the repo root on the path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from dotenv import load_dotenv
from shared.config import ROOT_DIR
load_dotenv(ROOT_DIR / ".env")

from langchain_core.messages import HumanMessage
from shared.graph.graph import build_graph

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Wayhop AI Support",
    page_icon="✈️",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Custom CSS — clean modern look
# ---------------------------------------------------------------------------

st.markdown("""
<style>
/* gradient header bar */
.wayhop-header {
    background: linear-gradient(135deg, #0f4c81 0%, #1a73e8 100%);
    border-radius: 12px;
    padding: 1.4rem 2rem;
    margin-bottom: 1.5rem;
    color: white;
}
.wayhop-header h1 { margin: 0; font-size: 1.8rem; font-weight: 700; }
.wayhop-header p  { margin: 0.3rem 0 0; font-size: 0.95rem; opacity: 0.85; }

/* example question buttons row */
.example-row { display: flex; flex-wrap: wrap; gap: 0.5rem; margin-bottom: 1rem; }

/* sidebar panel labels */
.debug-label {
    font-size: 0.75rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #888;
    margin-top: 0.8rem;
    margin-bottom: 0.2rem;
}
.debug-value { font-size: 0.9rem; }
.badge-green {
    display: inline-block;
    background: #d4edda; color: #155724;
    border-radius: 4px; padding: 1px 8px; font-size: 0.8rem;
}
.badge-red {
    display: inline-block;
    background: #f8d7da; color: #721c24;
    border-radius: 4px; padding: 1px 8px; font-size: 0.8rem;
}
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Session state initialisation
# ---------------------------------------------------------------------------

if "graph" not in st.session_state:
    st.session_state.graph = build_graph()

if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())

if "messages" not in st.session_state:
    st.session_state.messages = []   # list of {"role": "user"|"assistant", "content": str}

if "debug_info" not in st.session_state:
    st.session_state.debug_info = {}

if "queued_prompt" not in st.session_state:
    st.session_state.queued_prompt = None

# ---------------------------------------------------------------------------
# Process queued prompt (must run before sidebar renders so debug_info is fresh)
# ---------------------------------------------------------------------------

def _run_agent(user_text: str):
    """Invoke the graph, store reply, update debug_info."""
    config = {"configurable": {"thread_id": st.session_state.thread_id}}
    result = st.session_state.graph.invoke(
        {"messages": [HumanMessage(content=user_text)]},
        config=config,
    )
    reply = result["messages"][-1].content
    st.session_state.messages.append({"role": "user",      "content": user_text})
    st.session_state.messages.append({"role": "assistant", "content": reply})
    st.session_state.debug_info = result.get("debug_info", {})


if st.session_state.queued_prompt:
    prompt = st.session_state.queued_prompt
    st.session_state.queued_prompt = None
    _run_agent(prompt)

# ---------------------------------------------------------------------------
# Sidebar — Behind the Scenes
# ---------------------------------------------------------------------------

with st.sidebar:
    st.markdown("## Behind the Scenes")

    if not st.session_state.debug_info:
        st.caption("Send a message to see agent details here.")
    else:
        d = st.session_state.debug_info

        # Agent name
        st.markdown('<p class="debug-label">Agent</p>', unsafe_allow_html=True)
        st.markdown(f'<p class="debug-value"><strong>{d.get("agent_name", "—")}</strong></p>',
                    unsafe_allow_html=True)

        # Docs retrieved
        docs = d.get("docs", [])
        st.markdown('<p class="debug-label">Documents retrieved</p>', unsafe_allow_html=True)
        if docs:
            for doc in docs:
                st.markdown(f"- `{doc}`")
        else:
            st.caption("None")

        # Tools called
        tools = d.get("tools", [])
        st.markdown('<p class="debug-label">Tools called</p>', unsafe_allow_html=True)
        if tools:
            for t in tools:
                st.markdown(f"- `{t}`")
        else:
            st.caption("None")

        # Step (troubleshoot only)
        if d.get("step"):
            st.markdown('<p class="debug-label">Diagnostic step</p>', unsafe_allow_html=True)
            st.markdown(f'`{d["step"]}`')

        # Escalation
        st.markdown('<p class="debug-label">Escalated to human</p>', unsafe_allow_html=True)
        if d.get("escalated"):
            st.markdown('<span class="badge-red">Yes</span>', unsafe_allow_html=True)
            reason = d.get("escalation_reason", "")
            if reason:
                st.caption(reason)
        else:
            st.markdown('<span class="badge-green">No</span>', unsafe_allow_html=True)

    st.divider()
    if st.button("New conversation", use_container_width=True):
        st.session_state.thread_id  = str(uuid.uuid4())
        st.session_state.messages   = []
        st.session_state.debug_info = {}
        st.rerun()

# ---------------------------------------------------------------------------
# Main area — header
# ---------------------------------------------------------------------------

st.markdown("""
<div class="wayhop-header">
  <h1>✈️ Wayhop AI Support</h1>
  <p>Ask me anything about your eSIM — plans, coverage, refunds, troubleshooting, and more.</p>
</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Example question buttons (5 use cases)
# ---------------------------------------------------------------------------

EXAMPLES = [
    ("💳 Refund",          "I'd like a refund for my order WH-100001"),
    ("📶 Troubleshoot",    "My eSIM won't connect — no data"),
    ("🗺️ Plan advice",     "I'm travelling to Japan for 10 days. Which plan should I get?"),
    ("📦 Order status",    "Can you check the status of my order WH-100003?"),
    ("🧑‍💼 Human agent",    "I'd like to speak to a human agent please"),
]

cols = st.columns(len(EXAMPLES))
for col, (label, text) in zip(cols, EXAMPLES):
    if col.button(label, use_container_width=True):
        st.session_state.queued_prompt = text
        st.rerun()

# ---------------------------------------------------------------------------
# Chat history
# ---------------------------------------------------------------------------

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# ---------------------------------------------------------------------------
# Chat input
# ---------------------------------------------------------------------------

user_input = st.chat_input("Type your message…")
if user_input:
    st.session_state.queued_prompt = user_input
    st.rerun()
