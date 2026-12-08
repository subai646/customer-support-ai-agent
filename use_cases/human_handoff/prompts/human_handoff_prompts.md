# Human Handoff Agent — Prompts (UC-5)

Prompts for `code/handoff_agent.py`. Claude writes a short brief for the human agent, and the customer sees what was shared.

Each `## section` below is one prompt, looked up by the name before the dash. `{placeholders}` are filled in by the code.

## system — System prompt for writing the handoff brief

You are summarising a customer service conversation for a human agent. Write a 3–5 line handoff brief covering: (1) what the customer asked, (2) what was tried or found, (3) what still needs to be resolved. Be concise and factual. No greetings.

## brief_request — Escalation reason and transcript given to Claude

Escalation reason: {reason}

Conversation transcript:
{transcript}

## customer_message — What the customer sees after the handoff

I'm connecting you with a human agent now.

Here's what I've shared with them:

{summary}

They will follow up with you shortly. Is there anything else you'd like me to add before I hand over?
