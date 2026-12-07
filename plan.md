# Wayhop Agent — Build Plan

## What exists today

One supervisor + 3 RAG agents, all single-turn (no memory, no tools):

| Agent | Handles | Knowledge source |
|---|---|---|
| faq_agent | General eSIM questions | KB docs |
| travel_agent | Coverage / travel info | Public eSIM web pages |
| policy_agent | Policy explanations | KB docs |

No tools. No conversation memory. No escalation path.

---

## The 5 use cases to build

---

### UC-1 — Refund Request

**What we have:**
- policy_agent can explain the refund policy from documents.

**What is missing:**
- A tool to look up an order (by order ID) so the agent knows what was purchased.
- Eligibility logic: was it within 14 days? Was data used?
- Escalation path: the agent must NEVER decline a refund autonomously — borderline cases always go to a human.
- Multi-turn conversation to collect order ID and reason.

**"Done" looks like:**
- Customer says "I want a refund" → agent asks for order ID and reason.
- Agent looks up the order using the order-lookup tool.
- If clearly eligible (unused, within 14 days): agent approves and confirms.
- If borderline (outside window, partial use, technical failure): agent escalates to human with a summary — never says "no" itself.

**3 test questions:**
1. "I want a refund for my Japan plan." *(should ask for order ID)*
2. "My order is WH-100003, I never used the data, can I get a refund?" *(should approve)*
3. "I used half my data but the network was terrible, I want my money back." *(should escalate to human, not decline)*

---

### UC-2 — eSIM Won't Connect (Multi-turn Troubleshooting)

**What we have:**
- faq_agent can answer single troubleshooting questions from KB docs.

**What is missing:**
- Multi-turn memory so the agent remembers what steps have already been tried.
- A structured diagnostic flow: check eSIM status → check roaming toggle → restart device → escalate.
- Loop protection: after 3 failed steps, hand off to a human.
- Ability to ask clarifying questions (which device? iOS or Android?).

**"Done" looks like:**
- Customer says "my eSIM isn't working" → agent asks device type and what they see.
- Agent walks through steps one at a time, waits for confirmation before the next step.
- If resolved: conversation ends cleanly.
- If 3 steps fail: agent escalates with a summary of what was tried.

**3 test questions:**
1. "My eSIM is installed but I have no internet." *(should ask device type first)*
2. *(Follow-up)* "It's an iPhone 14, roaming is on but still nothing." *(should suggest next step)*
3. *(After 3 failed steps)* "Still not working." *(should escalate with what was tried)*

---

### UC-3 — Plan Recommendation

**What we have:**
- faq_agent and travel_agent can answer plan questions from documents.

**What is missing:**
- A profiling flow: ask destination, trip duration, and usage habits before recommending.
- A fake plan catalogue tool that returns real-looking plan options by destination.
- Recommendation logic that picks 2–3 best-fit plans and explains the trade-offs.
- A link-out at the end (or a next-step prompt) to purchase.

**"Done" looks like:**
- Customer says "I need a plan for Japan" → agent asks how many days and typical daily data use.
- Agent calls the plan catalogue tool → retrieves Japan plans.
- Agent recommends 2–3 options with reasoning (e.g. "best for light use", "best for streaming").
- Agent provides a purchase link or next step.

**3 test questions:**
1. "I'm going to Japan for 10 days, what plan should I get?" *(should ask usage habits)*
2. "Just recommend something for Europe, I mostly use maps and email." *(should give 2–3 options)*
3. "What's the cheapest plan for the US?" *(should return options ranked by price)*

---

### UC-4 — Order Status Lookup

**What we have:**
- Nothing. No order data, no lookup capability.

**What is missing:**
- A fake order database (a Python dict or JSON file with 5–10 realistic orders like WH-100001).
- An order-lookup tool the agent can call with an order ID.
- An agent that uses the tool, reads the result, and reports status back clearly.

**"Done" looks like:**
- Customer provides an order ID (e.g. "WH-100003") → agent calls the lookup tool.
- Agent reports: order status, plan purchased, purchase date, eSIM delivery status.
- If order not found: agent asks the customer to double-check the ID.
- If order delivered: agent offers to resend the QR code or installation instructions.

**3 test questions:**
1. "Where is my order WH-100001?" *(should return order details)*
2. "I haven't received my QR code, my order is WH-100005." *(should check status and offer to resend)*
3. "My order number is WH-999999." *(order not found — should handle gracefully)*

---

### UC-5 — Handoff to Human Agent

**What we have:**
- Nothing. There is no escalation path.

**What is missing:**
- A handoff node in the graph that can be triggered from any other agent.
- A reason field: why is this being escalated (customer requested / loop reached / borderline refund / etc.).
- A conversation summary: a 3–5 line natural-language brief generated by Claude so a human agent doesn't have to re-read the full transcript.
- A clear end state that tells the customer what happens next.

**"Done" looks like:**
- Any agent can trigger a handoff when needed.
- The handoff node generates a summary: "Customer asked about refund for WH-100003. Plan was used at 60%. Outside 14-day window. Needs human review."
- Customer is told: "I'm connecting you to a human agent. Here's what I've shared with them: [summary]."
- System logs the reason and summary (printed to console for now).

**3 test questions:**
1. "I want to speak to a real person." *(should trigger handoff immediately)*
2. *(After 3 failed troubleshooting steps)* "Still not working." *(auto-escalate with steps summary)*
3. "I want a refund but I used 80% of my data last month." *(refund agent should escalate rather than decline)*

---

## Architecture options

Before building, choose one of these approaches:

---

### Option A — Add nodes to the existing graph

Add UC-1 to UC-5 as new nodes in the current graph, all under the same supervisor.

**How it works:**
The supervisor routes every question to one of now 8 nodes. Multi-turn memory is added to the shared state so all agents see conversation history.

**Good because:** Simple to understand, one graph, no nesting.
**Risk:** The supervisor becomes complex — routing 8+ agents reliably is harder. Multi-turn logic lives in the same state as single-turn agents.

---

### Option B — Hierarchical graph (sub-graphs per use case)

Each of the 5 new use cases becomes its own sub-graph. A top-level supervisor routes to the right sub-graph. Each sub-graph manages its own multi-turn state independently.

**How it works:**
Top-level supervisor picks a domain (refund / troubleshooting / recommendation / order / handoff). Each domain is a mini-graph with its own steps, tools, and loop protection.

**Good because:** Each use case is self-contained and easier to test. Multi-turn logic doesn't bleed between use cases. Scales cleanly to 20+ use cases later.
**Risk:** More files, slightly more complex wiring.

---

### Option C — Agents with tools (ReAct pattern)

Each agent becomes a ReAct agent — it can decide to call tools (order lookup, plan catalogue, escalation trigger) mid-conversation, rather than following a fixed flow.

**How it works:**
Each agent gets a list of tools. Claude decides when to call them and what to do with the result. The graph is flat, same as today.

**Good because:** Flexible — the agent figures out the steps rather than hard-coding them. Less code to write per use case.
**Risk:** Less predictable — a ReAct agent might skip steps or call tools in the wrong order. Harder to test and audit.

---

## Recommendation (not a decision — your call)

Option B is best for this use case set. The 5 new use cases have very different shapes:
- UC-2 (troubleshooting) needs strict multi-turn steps with loop protection.
- UC-1 (refund) needs an audit trail and a hard rule (never decline).
- UC-4 (order lookup) is single-turn with a tool call.

Mixing these in one flat graph creates fragile routing. Sub-graphs keep each use case clean and testable independently.

Option C (ReAct) is worth considering for UC-3 (plan recommendation), where the conversation is more open-ended.

A hybrid is also valid: Option B for UC-1, UC-2, UC-5; Option C for UC-3 and UC-4.
