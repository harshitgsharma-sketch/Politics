# Politics: do the people who call Indian elections get them right?

> **Part 6 of 6 · [Is it actually true?](https://github.com/harshitgsharma-sketch)**, a series that tests popular beliefs with public data. ← [Ayurveda](https://github.com/harshitgsharma-sketch/Ayurveda)

**Like you're 10:** before an election, TV channels and exit polls tell you who will win. This project writes down what they said, waits for the real result, and checks who was right.

## What we found

- **Exit polls under-state the winner.** The winner's seats came in higher than the exit polls said in 10 of 11 elections.
- **Women's cash schemes don't save a sitting government.** Governments with a scheme in force were re-elected 7 of 12 times, against 20 of 42 without one. That gap could easily be luck.
- **The BJP needs about a +2 point swing back from 2024 to keep Uttar Pradesh in 2027.**
- **The delimitation bill gives the Hindi belt 57 fewer seats than its population would.**

The tests were written down before the data were analysed: [hypotheses](research/01_hypotheses.md), then [results](research/02_findings.md).

## Where to go next

- [`knowledge/`](knowledge/README.md): what each news channel says and how it leans, dated predictions and locked forecasts
- [`data/elections/`](data/elections/README.md): election results, every row traced to its source
- [`research/`](research/): the hypotheses, results and coding sheets
- [`dashboard/`](dashboard/): the source for the *India Politics 2016–2031* dashboard

Every value in `dashboard/data/` is traced in `data/provenance/` and checked by `tools/audit_provenance.py`.

Research, not voting advice.
