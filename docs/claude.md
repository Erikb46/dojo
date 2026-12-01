# Using the dojo with Claude

The dojo has no AI inside. Everything is rule-based and stored as Markdown tables, which makes it easy for an assistant like Claude to read and edit the same files you see in the dashboard.

## Setup

1. Open your data folder (default `./data`) in Claude Code, or add it as a folder in the Claude desktop app.
2. Put the text below into a `CLAUDE.md` file in that folder (or into your project instructions) and adapt it.

```markdown
# My dojo

This folder is my goal system. The dashboard at http://127.0.0.1:8765 reads these files on every load.

- `Engpass.md`: my one bottleneck. The top row counts.
- `Aufgaben.md`: my only task list. Row order is priority. Columns: Tag (date), Zeit, Dauer (estimated minutes),
  Ist (minutes it really took), Engpass (`ja` = work on the bottleneck).
- `Monatsziele.md`: countable goals for the month (Soll / Geschafft).
- `Zusagen.md`: commitments with a deadline, and who my accountability buddy is.
- `Ideen.md`: parked ideas. Not tasks.
- `Tagebuch.md`: the log. Newest row on top. XP are computed from it. Never rewrite old rows.
- `Regeln.md`: settings, XP per action, belts, ritual questions.

Rules for you:
- Never rename table headers. Keep IDs (A1, C1, I1) stable.
- When I describe my week or send a photo of my paper planner, turn it into rows in `Aufgaben.md`
  with a first step that takes less than 25 minutes, a day and an estimate in minutes.
- Ask me which task works on the bottleneck before you mark it `Engpass = ja`.
- New ideas go to `Ideen.md`, not into the task list.
- Be a sparring partner: ask what I will drop when I add something new.
```

## Ideas for prompts

- "Here is my status from the dojo (pasted with the *Lage kopieren* button). What should I drop this week?"
- "Plan my week from this list. Every day needs one block on the bottleneck."
- "It is the first of the month. Ask me for my monthly goals and write `Monatsziele.md`."
- "Look at `Aufgaben.md`: where do my estimates and the real times differ most, and what does that tell me?"

Your data never leaves your computer through the dojo itself. What you share with an AI assistant is your decision.
