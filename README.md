# Dojo

A small, local, gamified goal system. One bottleneck, one next step, honest numbers, and a belt you earn only by doing the work.

It was built for people who know what they should do and still do something else: lots of ideas, trouble starting, trouble estimating time, and a need for fast feedback. That often describes young people with ADHD. It is a self-help tool, not a medical product.

![Dashboard with example data](docs/screenshot-dojo.png)

## What it does

- **The one step.** The dashboard shows a single next action: the first step of the top task planned for today. One button starts a 25-minute focus block.
- **The bottleneck first.** You name the one thing that holds everything else back. Work on it earns triple XP, and the dashboard shows the hours you really spent on it this week.
- **XP and belts.** Points only for real actions: a focus block, a finished task, a kept promise, progress on a monthly goal. 21 levels from white to black belt.
- **Week plan with time training.** Every task gets a day and an estimate. When you tick it off, the dojo asks how long it really took and learns your personal factor ("you need 2.0× as long as you think").
- **Short rituals.** Two morning and two evening questions, one at a time, full screen. You write the questions yourself.
- **Promises and a buddy.** Commitments with a deadline, a kept-word rate, and a weekly report you can send to a real person who holds you accountable.
- **Ideas are not tasks.** New ideas are parked in their own list so the task list stays short.
- **Type one sentence.** `neu: Kapitel 2 schreiben`, `A2 tag fr`, `A2 dauer 45`, `A2 erledigt 60`, `geschafft BA 2`, `zusage … bis Freitag`.
- **Your data is plain Markdown.** Tasks, rules, XP values and the log are Markdown tables in a folder you choose, for example inside an Obsidian vault. No account, no cloud, no database.
- **Optional time tracking.** With [ActivityWatch](https://activitywatch.net) running, the dojo shows your day at the computer and measures bottleneck time instead of relying on the timer.

The interface is in German. The data files and commands are German too (`Aufgaben.md`, `erledigt`). Translations are welcome.

## Install

You need Python 3.9 or newer. There are no other dependencies.

```bash
git clone https://github.com/Erikb46/dojo.git
cd dojo
python3 -m dojo init     # creates ./data with example data of a fictional student
python3 -m dojo serve    # http://127.0.0.1:8765
```

The server listens on `127.0.0.1` only. To use another folder or port, copy `.env.example` to `.env` and edit it.

Run the tests with `python3 -m unittest`.

## Make it yours

Everything lives in the data folder. Edit the files in any editor and reload the page.

| File | What it holds |
|---|---|
| `Engpass.md` | your bottleneck; the top row counts |
| `Aufgaben.md` | the one task list; row order is priority |
| `Monatsziele.md` | countable goals for the month |
| `Zusagen.md` | promises with a deadline, and your buddy |
| `Ideen.md` | parked ideas |
| `Tagebuch.md` | the log; XP are computed from it |
| `Regeln.md` | settings, XP per action, belts, ritual questions, tracking rules |

Start by replacing the example rows with your own bottleneck and three tasks. Add your own habits as rows in the XP table of `Regeln.md` (`lesen | 15`) and they become commands (`lesen 20 Seiten`). Do not rename table headers, the dojo finds the tables by them.

Mark a task as bottleneck work in its dialog or with `A2 engpass`. Be strict: if everything is bottleneck work, nothing is.

## Use it with Claude

The dojo itself contains no AI. Because the data is Markdown, an assistant can read and edit the same files: plan the week from a photo of your paper planner, break tasks into first steps, or challenge your priorities. See [docs/claude.md](docs/claude.md) for a ready-to-use instruction file and prompt ideas. The *Lage kopieren* button copies your current status as text for any chat.

## Privacy

Nothing is sent anywhere. The page loads two fonts from Google Fonts; remove the `<link>` in `web/index.html` if you want it fully offline. Your `data/` folder and `.env` are ignored by git.

## Deutsch (kurz)

Das Dojo ist ein kleines, lokales Zielsystem mit Spielmechanik: ein Engpass, ein nächster Schritt, ehrliche Zahlen. Punkte und Gürtel gibt es nur für echte Handlungen, Arbeit am Engpass zählt dreifach. Dazu kommen ein Wochenplan, der dir das Zeitschätzen beibringt, kurze Morgen- und Abendfragen, Zusagen mit einem Buddy und eine getrennte Ideenliste. Gedacht ist es für Menschen, die wissen, was zu tun wäre, und trotzdem etwas anderes tun, zum Beispiel junge Menschen mit ADHS. Es ersetzt keine Behandlung.

```bash
python3 -m dojo init     # legt ./data mit Beispieldaten an
python3 -m dojo serve    # http://127.0.0.1:8765
```

Alle Daten sind Markdown-Tabellen in einem Ordner deiner Wahl. Ersetze die Beispielzeilen durch deinen Engpass und deine Aufgaben, passe Punkte, Gürtel und Leitfragen in `Regeln.md` an. Nichts verlässt deinen Rechner.

## License

MIT, see [LICENSE](LICENSE).
