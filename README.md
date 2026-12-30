# Smart Food Delivery Agent

**Demo video:** [demo/assignment-1-demo.mp4](demo/assignment-1-demo.mp4) · **Report:** [docs/Assignment_1_Report.pdf](docs/Assignment_1_Report.pdf) · **Portfolio:** [mohsin-sajjad-ml.github.io](https://mohsin-sajjad-ml.github.io/#assignment-1)

Assignment 1, Agent Based Modeling (University of Central Punjab).

Seven single-agent architectures solve the same food-delivery problem: take one
order from the restaurant to the customer by choosing between three routes.
All agents run in one shared environment and on the same three test cases, so
any difference in the results comes from the agent's architecture.

## Requirements

- Python 3.10 or newer
- `main.py` needs nothing else (standard library only)
- `diagrams.py` needs `matplotlib`
- `build_report.py` needs `matplotlib` and `python-docx`

```bash
pip install matplotlib python-docx
```

## How to run

Run these from this folder.

```bash
python main.py           # run all agents on the three test cases
python diagrams.py       # redraw the seven architecture diagrams
python build_report.py   # rebuild the Word report
```

| Command | What it produces |
|---|---|
| `python main.py` | Prints each agent's reasoning and the comparison tables, and saves them to `results.txt` |
| `python diagrams.py` | Seven PNG files in `diagrams/` |
| `python build_report.py` | `Assignment_1_Report.docx`, with tables taken from a fresh run |

## Interactive demo

```bash
python app.py
```

This starts a small local server and opens http://127.0.0.1:8000 in the
browser. Press Ctrl+C in the terminal to stop it. It needs no extra packages.

- Pick one of the three test cases, or set the time of day, weather, urgency,
  deadline and traffic yourself.
- The map shows each agent as a numbered dot on the route it chose, green if
  on time and red if late.
- Each agent card shows its route, time against the deadline, actions and
  reasoning, with a link to its architecture diagram.
- On the Learning card, "Practise 20 deliveries here" lets the agent gain
  experience in the current conditions, and "Reset learning" restores it.

The page calls the real Python agents in `agents/`; nothing is re-implemented
in the browser. Add `#case2` or `#case3` to the address to open on that case.

`build_report.py` overwrites the Word file. Make manual edits, such as the
title page, after the last rebuild.

## The agents

| # | Agent | How it decides | File |
|---|---|---|---|
| 1 | Simple Reflex | Fixed IF-THEN rules on the current percept only | `agents/simple_reflex.py` |
| 2 | Model-Based Reflex | The same rules, applied to a remembered internal state | `agents/model_based.py` |
| 3 | Goal-Based | Keeps the routes that meet the deadline, takes the fastest | `agents/goal_based.py` |
| 4 | Utility-Based | Scores each route on time, distance, traffic and cost | `agents/utility_based.py` |
| 5 | Learning | Picks the route with the best average feedback from past deliveries | `agents/learning.py` |
| 6 | Hierarchical | Splits the delivery into five tasks and completes them in order | `agents/hierarchical.py` |
| 7 | Contextual | Uses time of day, urgency and road alerts to adjust estimates and weights | `agents/contextual.py` |

The brief says "six agent types" in places, but its table lists seven, so all
seven are implemented.

## The environment

Defined in `environment.py`.

| Route | Distance | Toll | Cost | Notes |
|---|---|---|---|---|
| A | 5 km | Rs 0 | Rs 75 | Shortest, through the city centre |
| B | 10 km | Rs 0 | Rs 150 | Ring road with an underpass |
| C | 6 km | Rs 50 | Rs 140 | Expressway with a toll plaza |

- Speed depends on traffic: light 40 km/h, moderate 30 km/h, heavy 15 km/h.
- Rain makes every route 30% slower.
- Two effects are not visible in the traffic feed: Route C's toll plaza adds
  6 minutes at rush hour, and Route B's underpass floods in rain.
- Each agent receives two percepts, `ORDER_PLACED` and `FOOD_PICKED_UP`. In
  Case 3 the second percept has no traffic reading.

## Test cases

| Case | Situation | Deadline |
|---|---|---|
| 1 | Normal traffic and good weather | 30 min |
| 2 | Heavy traffic with multiple available routes (rush hour) | 25 min |
| 3 | Heavy traffic, rain and an urgent delivery | 20 min |

## Files

```
environment.py            routes, time and cost model, the three test cases
agents/                   one file per agent, plus base.py (shared state handling)
main.py                   runs every agent on every test case
app.py                    local web server for the interactive demo
ui/index.html             the demo page
diagrams.py               draws the architecture diagrams
build_report.py           builds the Word report
diagrams/                 the seven diagram images
results.txt               output of the last run of main.py
Assignment_1_Report.docx  the report for submission
```
