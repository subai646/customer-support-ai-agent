# Troubleshooting Agent — Prompts (UC-2)

Messages for the fixed 3-step diagnostic in `code/troubleshoot_agent.py`. The code controls the order of steps and escalates after step 3.

Each `## section` below is one prompt, looked up by the name before the dash. `{placeholders}` are filled in by the code.

## ask_device — Turn 0: identify device and symptom

I'll help you troubleshoot. First — are you on **iPhone or Android**? And what do you see right now: no signal at all, or signal but no data?

## step_1_esim_line — Step 1: check the eSIM line is on

Let's start with the basics.

Go to **Settings > Mobile / Cellular** and check:
- Is the Wayhop eSIM line listed?
- Is **"Turn On This Line"** toggled **on**?

Let me know what you see.

## step_2_data_roaming — Step 2: check data roaming and data line

Next, let's check roaming.

Still in **Settings > Mobile / Cellular**, tap the Wayhop line and confirm:
- **Data Roaming** is switched **on**
- Wayhop is selected as your **mobile data** source

Any change after enabling these?

## step_3_restart — Step 3: full device restart

Let's try a full restart.

**Power your device off completely**, wait 30 seconds, then turn it back on. Once it restarts, check if you have a data connection on the Wayhop line.

Does that resolve it?

## resolved — Customer confirms it works

That's great to hear — your eSIM is now connected! If you need anything else, don't hesitate to ask. Have a great trip!

## escalate — All 3 steps failed → hand off to a human

I've walked you through all the standard steps and your eSIM is still not connecting. I'm escalating this to a human agent who can investigate further — I've shared a full summary of what we tried with them.

## connect_human — Customer asks for a human at any point

Of course, connecting you to a human agent now.
