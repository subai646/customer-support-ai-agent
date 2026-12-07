"""
cli.py
Entry point — runs the Wayhop agent in your terminal.

Multi-turn support: each session gets a unique thread_id.
The MemorySaver in graph.py keeps the full conversation state
alive across turns so agents like troubleshoot and refund
remember where they are in the flow.

Usage (from the repository root):
    python -m shared.cli
"""

import os
import sys
import uuid
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from dotenv import load_dotenv
from shared.config import ROOT_DIR
load_dotenv(ROOT_DIR / ".env")

if not os.getenv("ANTHROPIC_API_KEY"):
    raise EnvironmentError(
        "ANTHROPIC_API_KEY not found. "
        "Copy .env.example to .env and add your key."
    )

from langchain_core.messages import HumanMessage
from shared.graph.graph import build_graph


def run():
    print("=" * 55)
    print("  Wayhop AI Agent")
    print("=" * 55)
    print("Ask about eSIMs, plans, orders, refunds, or coverage.")
    print("Type 'quit' to exit.\n")

    app       = build_graph()
    thread_id = str(uuid.uuid4())           # unique ID per session
    config    = {"configurable": {"thread_id": thread_id}}

    while True:
        try:
            question = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if question.lower() in ("quit", "exit", "q"):
            print("Goodbye!")
            break

        if not question:
            continue

        result = app.invoke(
            {"messages": [HumanMessage(content=question)]},
            config=config,
        )
        answer = result["messages"][-1].content
        print(f"\nAgent: {answer}\n")
        print("-" * 55 + "\n")


if __name__ == "__main__":
    run()
