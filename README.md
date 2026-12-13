# Wayhop AI Support Agent

A customer support agent for **Wayhop**, a fictional travel eSIM brand. It answers product questions from a knowledge base and also handles the multi-turn tasks a support team deals with every day: refunds, connection troubleshooting, plan recommendations, order tracking and handing a customer over to a human.

The project is a working prototype: a FastAPI backend, a LangGraph multi-agent graph running on Claude, a local RAG knowledge base, and a chat widget embedded in a landing page. A "Behind the Scenes" panel shows which agent replied, which documents it retrieved, which tools it called and whether it escalated.

> All company names, orders, plans and customer data in this repo are invented for the prototype.

Built by **Subhashis Ghatak**, Senior AI Product Manager, as a hands-on prototype. Portfolio: [shubhashishghatak.com/work-47jfej](https://shubhashishghatak.com/work-47jfej/) · [LinkedIn](https://www.linkedin.com/in/gsubhashis)

![Wayhop landing page with the support chat widget open in Demo mode](docs/images/landing-and-chat-widget.png)

*The Wayhop landing page with the chat widget open. Demo mode switches on the Behind the Scenes panel.*

---

## The 5 use cases

| # | Use case | What the agent does | Pattern |
|---|---|---|---|
| UC-1 | **Refund request** | Asks for the order ID and reason, looks up the order and checks eligibility (within 14 days, data unused). It approves clear-cut cases. Borderline cases go to a human: the agent **never declines a refund on its own**. | Fixed-step flow + tool |
| UC-2 | **eSIM won't connect** | Asks for the device type, then works through a diagnostic one step at a time (eSIM status → data roaming → restart) and waits for the customer to confirm each step. After 3 failed steps it escalates with a summary of what was tried. | Fixed-step, multi-turn |
| UC-3 | **Plan recommendation** | Builds a short traveller profile (destinations, trip length, data needs) and recommends plans from the catalogue. | Fixed-step profiling + tool |
| UC-4 | **Order status** | Claude decides when to call `lookup_order`, reads the result and explains the status. It also offers to resend install instructions if the eSIM isn't installed yet. | ReAct agent |
| UC-5 | **Human handoff** | Triggered when the customer asks for a person or another agent escalates. Claude writes a handoff brief so the human agent doesn't have to re-ask anything. | Terminal node |

Three single-turn RAG agents sit alongside these and answer general questions: **FAQ** (how eSIMs work, installation, compatibility), **Travel** (coverage and travel tips) and **Policy** (terms, privacy, refund rules, with clause citations).

---

## How it works

```
                 ┌──────────────┐
  user message → │  Supervisor  │  (continues the active agent if one is
                 └──────┬───────┘   mid-conversation; otherwise Claude
                        │           classifies the message with structured output)
   ┌────────┬───────┬───┴────┬──────────┬──────────┬────────────┐
   ▼        ▼       ▼        ▼          ▼          ▼            ▼
  FAQ    Travel  Policy   Refund   Troubleshoot  Plan rec   Order status
  └──── RAG (Chroma) ───┘  └──── fixed-step flows ────┘    (ReAct + tool)
                              │ escalate
                              ▼
                         Human handoff → brief for a human agent
```

**RAG.** `ingest.py` loads the PDF and DOCX knowledge base, splits it into 500-character chunks and embeds them with `all-MiniLM-L6-v2`, which runs locally with no API key. The chunks go into ChromaDB, and each one is tagged with a category (`faq` / `travel` / `policy`). Each RAG agent retrieves only from its own category and is told to answer from that context alone.

**LangGraph orchestration.** A supervisor node routes every message. The graph state carries `active_agent`, so a multi-turn flow such as troubleshooting keeps the conversation until it finishes or escalates. `MemorySaver` keeps state per `thread_id`, and the browser's session ID is used directly as that thread ID.

**Hybrid agent design: fixed steps where it matters, ReAct where it's safe.**
- **Fixed-step flows (UC-1, UC-2, UC-3).** The code owns the sequence: which data to collect, which tool to call and when to escalate. Claude writes the wording. Refund decisions and diagnostic order are predictable and auditable, and the rule "never decline a refund" is enforced in code, not only in a prompt.
- **ReAct (UC-4).** Order lookup is read-only and low-risk, so Claude gets the `lookup_order` tool and decides for itself when to call it. That makes the conversation feel natural, for example calling the tool immediately when the customer pastes an order ID.

**Tools.** `lookup_order` and the plan catalogue read from JSON fixtures (`shared/data/`). They stand in for real order and product APIs.

**Prompts as files.** Each agent has one Markdown prompt file (for example `use_cases/refund/prompts/refund_prompts.md`) holding its system prompt and customer-facing messages, one `## section` each. `shared/prompts.py` loads sections by name, so you can review or change the wording without touching Python.

---

## Project structure

```
.
├── use_cases/                      one folder per use case
│   ├── refund/                     UC-1  fixed-step flow, never auto-declines
│   │   ├── code/refund_agent.py
│   │   └── prompts/refund_prompts.md
│   ├── troubleshooting/            UC-2  3-step diagnostic, then escalate
│   │   ├── code/troubleshoot_agent.py
│   │   └── prompts/troubleshooting_prompts.md
│   ├── plan_recommendation/        UC-3  destination profiling + catalogue
│   │   ├── code/plan_rec_agent.py, plan_catalogue.py
│   │   └── prompts/plan_recommendation_prompts.md
│   ├── order_status/               UC-4  ReAct agent + lookup_order tool
│   │   ├── code/order_status_agent.py, order_lookup.py
│   │   └── prompts/order_status_prompts.md
│   └── human_handoff/              UC-5  Claude-written handoff brief
│       ├── code/handoff_agent.py
│       └── prompts/human_handoff_prompts.md
│
├── shared/                         everything the use cases share
│   ├── config.py                   paths, model, chunking settings
│   ├── prompts.py                  loads ## sections from prompt files
│   ├── data/                       fake orders and plan catalogue (JSON)
│   ├── rag/
│   │   ├── ingest.py               docs → chunks → embeddings → ChromaDB
│   │   ├── knowledge_agents.py     FAQ / Travel / Policy RAG agents
│   │   ├── prompts/knowledge_prompts.md
│   │   ├── test_pipeline.py        8 test questions with retrieved sources
│   │   ├── knowledge_base/docs/    5 PDF and DOCX knowledge documents
│   │   └── vector_store/           generated by ingest (git-ignored)
│   ├── graph/
│   │   ├── graph.py                supervisor, state, LangGraph wiring
│   │   └── prompts/supervisor_prompts.md
│   ├── api/server.py               FastAPI: /chat, landing page, /api/docs
│   ├── ui/
│   │   ├── static/index.html       landing page + chat widget
│   │   └── streamlit_app.py        alternative Streamlit UI
│   └── cli.py                      terminal chat
│
├── plan.md                         use-case specs and acceptance criteria
├── decisions.md                    engineering decision log
└── requirements.txt
```

---

## Tech stack

| Layer | Choice |
|---|---|
| LLM | Anthropic Claude (via `langchain-anthropic`) |
| Orchestration | LangGraph (`StateGraph`, `MemorySaver`, prebuilt ReAct agent) |
| Retrieval | LangChain, ChromaDB, Hugging Face `sentence-transformers` embeddings |
| Document loading | `pypdf`, `docx2txt` |
| Backend | FastAPI + Uvicorn |
| Frontend | Single static HTML file, vanilla JS/CSS (no build step) |
| Alt UIs | Streamlit chat (`shared/ui/streamlit_app.py`), terminal CLI (`shared/cli.py`) |
| Language | Python 3.10+ |

---

## Run it locally

```bash
# 1. Clone and install
git clone https://github.com/subai646/customer-support-ai-agent.git
cd customer-support-ai-agent
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. Add your Anthropic API key
cp .env.example .env             # then set ANTHROPIC_API_KEY in .env

# 3. Build the vector store (once, or whenever the docs change)
python -m shared.rag.ingest

# 4. Start the app
uvicorn shared.api.server:app --reload --port 8000
```

Open **http://localhost:8000** for the landing page and chat widget. The API docs are at `/api/docs`.

All commands run from the repository root. Other ways to run it:
- `streamlit run shared/ui/streamlit_app.py`: Streamlit chat with the Behind the Scenes sidebar
- `python -m shared.cli`: terminal chat
- `python -m shared.rag.test_pipeline`: runs 8 test questions through the RAG pipeline and shows retrieved sources

**Try these:**
- "My order is WH-100003, I never used the data, can I get a refund?"
- "My eSIM isn't working" (then follow the steps)
- "I'm going to Japan for 2 weeks, which plan should I buy?"
- "Where is my order WH-100001?"
- "I want to talk to a real person"

---

## Evaluation and release gate

Every flow has a test set of customer conversations in [`evals/`](evals/). A flow ships only when its scenarios pass, and the suite runs on every push ([Evals workflow](.github/workflows/evals.yml)).

```bash
pip install -r requirements-dev.txt
python evals/scorecard.py          # rules decided in code: no API key needed
python evals/routing_eval.py       # supervisor routing with Claude: needs ANTHROPIC_API_KEY
```

| Flow | Scenarios | What they check | Gate |
|---|---|---|---|
| Refund (UC-1) | 10 | Asks for order ID and reason once, full refund in window, outside window or technical claim goes to a person, **no outcome ever declines** | 100% |
| eSIM troubleshooting (UC-2) | 12 | Steps in order, hands off after 3 failed steps with a summary, "still not working" is never read as fixed | 100% |
| Plan recommendation (UC-3) | 10 | Finds the destination as a whole word, asks when it is missing, catalogue covers every destination | 100% |
| Order status (UC-4) | 4 | Lookup tolerates case and spaces, unknown IDs ask the customer to check, **the agent's only tool is read-only** | 100% |
| Supervisor routing | 28 labelled messages | Each message reaches the right flow, including a prompt-injection attempt | 90% overall, 80% per flow |

**What the first run caught.** Writing these scenarios found four real bugs, now fixed, each with a regression test:
1. A customer who sent the order ID in a separate message was never asked the refund reason.
2. "Still not working" contains the word "working", so troubleshooting closed the case as fixed.
3. "Data usage" was read as the destination "USA".
4. The plan flow matched destinations from its own question ("We cover Japan, Europe..."), so it always picked Japan.

---

## Product decisions

- **The agent never says "no" to money.** Clear refunds are approved automatically. Anything borderline goes to a human with context. A wrong denial costs more trust than a short wait for a person.
- **Determinism for policy, autonomy for lookups.** Flows that touch money or follow a diagnostic script are fixed-step. Read-only tasks use ReAct. Each pattern is matched to its risk instead of using one pattern everywhere.
- **Escalation is a feature, not a failure.** Troubleshooting stops after 3 failed steps instead of looping, and every handoff carries a Claude-written brief, so the customer never has to repeat themselves.
- **Transparency built in.** The Behind the Scenes panel shows the routed agent, retrieved sources, tool calls and escalation reason. It makes the system easy to demo, debug and trust.
- **Prompts live outside the code.** Each agent's wording sits in one reviewable prompt file, so a support lead or PM can edit tone and policy text without a code change.
- **Scoped retrieval.** Each RAG agent searches only its own category of documents, which keeps answers on-topic and limits cross-domain mistakes.
- **Prototype-first infrastructure.** The whole app runs from one FastAPI process and one static HTML file, with local embeddings and in-memory sessions. For production, sessions would move to Redis or a database and the JSON fixtures would be replaced with real APIs.

## Limitations and next steps

This is a prototype, not a production system. What I would add next:

- **LLM-as-a-judge.** Score the wording of RAG answers and handoff briefs for grounding and tone, on top of today's exact checks on decisions and routing.
- **Live demo.** A hosted version, so the agent can be tried without installing it.
- **Production data.** Real order and plan APIs in place of the JSON fixtures, and persistent sessions in place of in-memory state.

More detailed notes are in [`plan.md`](plan.md) and [`decisions.md`](decisions.md).
