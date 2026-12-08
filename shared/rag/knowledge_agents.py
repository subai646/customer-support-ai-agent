"""
knowledge_agents.py — single-turn RAG agents (FAQ, Travel, Policy)

Each agent retrieves only from its own document category in ChromaDB
and answers from that context alone. Prompts live in prompts/knowledge_prompts.md.
"""

from pathlib import Path

from langchain_anthropic import ChatAnthropic
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from shared.config import VECTOR_STORE_DIR, EMBEDDING_MODEL, CHROMA_COLLECTION, CLAUDE_MODEL
from shared.prompts import PromptLibrary

_prompt = PromptLibrary(Path(__file__).resolve().parent / "prompts" / "knowledge_prompts.md")


def get_vectorstore() -> Chroma:
    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    return Chroma(
        collection_name=CHROMA_COLLECTION,
        embedding_function=embeddings,
        persist_directory=str(VECTOR_STORE_DIR),
    )


def _answer_from_kb(state: dict, category: str, agent_name: str) -> dict:
    question = state["messages"][-1].content
    docs     = get_vectorstore().similarity_search(question, k=5, filter={"category": category})
    context  = "\n\n---\n\n".join(d.page_content for d in docs)
    response = ChatAnthropic(model=CLAUDE_MODEL).invoke([
        SystemMessage(content=_prompt(f"{category}_system")),
        HumanMessage(content=_prompt("question_with_context", context=context, question=question)),
    ])
    return {
        "messages":     [AIMessage(content=response.content)],
        "active_agent": "",
        "debug_info":   {
            "agent_name": agent_name,
            "docs":       sorted({d.metadata.get("source_file", "?") for d in docs}),
            "tools":      [],
            "escalated":  False,
            "escalation_reason": "",
        },
    }


def faq_agent(state: dict) -> dict:
    return _answer_from_kb(state, "faq", "FAQ Agent")


def travel_agent(state: dict) -> dict:
    return _answer_from_kb(state, "travel", "Travel Agent")


def policy_agent(state: dict) -> dict:
    return _answer_from_kb(state, "policy", "Policy Agent")
