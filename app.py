# app.py

import streamlit as st
import sys
import io
from contextlib import redirect_stdout
from datetime import datetime
from dotenv import load_dotenv
import os

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"))

from run_agent import run_agent
from src.memory import retrieve_relevant_memories, _get_collection

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Research Agent",
    page_icon="🔍",
    layout="wide"
)

# ── Title ──────────────────────────────────────────────────────────────────────
st.title("🔍 Research Agent")
st.caption("LangGraph agent with tool use, memory, and failure recovery")

# ── Layout: two columns ────────────────────────────────────────────────────────
col_main, col_memory = st.columns([2, 1])

# ── Memory sidebar (right column) ─────────────────────────────────────────────
with col_memory:
    st.subheader("🧠 Long-term Memory")

    if st.button("Refresh Memory"):
        st.rerun()

    try:
        collection = _get_collection()
        count = collection.count()
        st.caption(f"{count} memories stored")

        if count > 0:
            results = collection.get(limit=5, include=["documents", "metadatas"])
            for i, (doc, meta) in enumerate(zip(
                results["documents"],
                results["metadatas"]
            )):
                with st.expander(f"Memory {i+1} — {meta.get('timestamp', '')[:10]}"):
                    st.write(doc)
                    st.caption(f"Task: {meta.get('task', '')[:80]}")
        else:
            st.info("No memories yet. Run a task to create memories.")

    except Exception as e:
        st.error(f"Memory unavailable: {str(e)[:100]}")

# ── Main area (left column) ───────────────────────────────────────────────────
with col_main:
    st.subheader("Ask the Agent")

    # Task input
    task = st.text_area(
        "Enter your task:",
        placeholder="e.g. Search the web to find what year Python was first released, then calculate how many years ago that was.",
        height=100
    )

    run_button = st.button("▶ Run Agent", type="primary", disabled=not task.strip())

    if run_button and task.strip():
        st.divider()

        # ── Agent thinking section ─────────────────────────────────────────────
        st.markdown("**Agent thinking...**")
        thinking_container = st.container()

        with thinking_container:
            log_placeholder = st.empty()

        st.divider()
        result_placeholder = st.empty()

        # ── Capture agent output in real time ─────────────────────────────────
        log_lines = []
        full_output = io.StringIO()

        class LiveCapture(io.StringIO):
            """
            Custom StringIO that updates the Streamlit display
            every time something is written to it.
            """
            def write(self, text):
                super().write(text)
                if text.strip():
                    log_lines.append(text.strip())
                    # Update the display with all lines so far
                    log_placeholder.code(
                        "\n".join(log_lines),
                        language=None
                    )
                return len(text)

        # Run the agent with stdout redirected to our live capture
        start_time = datetime.now()
        capture = LiveCapture()

        try:
            with redirect_stdout(capture):
                final_answer = run_agent(task)

            elapsed = (datetime.now() - start_time).seconds

            # ── Final answer ──────────────────────────────────────────────────
            result_placeholder.success("✅ Task complete")
            st.markdown("### Answer")
            st.markdown(final_answer)
            st.caption(f"Completed in {elapsed}s")

        except Exception as e:
            result_placeholder.error(f"❌ Agent error: {str(e)[:200]}")

        # Refresh memory panel after task completes
        st.rerun()