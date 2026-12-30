"""
build_report.py - build the Word report from the live results.

Usage:  python build_report.py
Runs the agents, redraws the diagrams and writes Assignment_1_Report.docx.
The result tables come straight from the program, so they always match it.
"""

import io
import contextlib

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

import diagrams
import main
from agents import LearningAgent
from environment import ROUTES, TEST_CASES, evaluate, route_cost

OUTPUT = "Assignment_1_Report.docx"
HEADER_FILL = "DCE9F7"

SOURCE_FILES = [
    "environment.py",
    "agents/base.py",
    "agents/simple_reflex.py",
    "agents/model_based.py",
    "agents/goal_based.py",
    "agents/utility_based.py",
    "agents/learning.py",
    "agents/hierarchical.py",
    "agents/contextual.py",
    "main.py",
]

# One entry per agent: (name, diagram function, description paragraphs)
AGENT_SECTIONS = [
    ("Simple Reflex Agent", diagrams.simple_reflex, "agents/simple_reflex.py", [
        "This agent looks at the current percept only and applies fixed IF-THEN rules. "
        "Its main rule is: IF traffic on the default (shortest) route is heavy THEN take "
        "the alternative route with light traffic. Two more rules handle rain (use the rain "
        "cover) and urgent orders (mark as priority).",
        "It has no memory. If the current percept is missing a reading, the rule that needs "
        "that reading cannot fire. This is what happens in Case 3, where the traffic feed is "
        "down at pickup time.",
    ]),
    ("Model-Based Reflex Agent", diagrams.model_based, "agents/model_based.py", [
        "This agent uses the same IF-THEN rules, but applies them to an internal state "
        "instead of the raw percept. The state holds the order status, the current route, "
        "the last known traffic on every route, the weather, the urgency and the deadline.",
        "Each new percept updates the state. When a percept has no traffic reading, the "
        "agent keeps the last value it saw, so it still knows about heavy traffic in Case 3.",
    ]),
    ("Goal-Based Agent", diagrams.goal_based, "agents/goal_based.py", [
        "This agent has an explicit goal: deliver the order within the required time. It "
        "predicts the travel time of every route, keeps the routes that achieve the goal, "
        "and takes the one with the largest safety margin (the fastest).",
        "It looks ahead, which the reflex agents cannot do. Its limit is that it cares only "
        "about the goal: it ignores cost, so it can choose an expensive route when a cheaper "
        "one would also arrive on time.",
    ]),
    ("Utility-Based Agent", diagrams.utility_based, "agents/utility_based.py", [
        "This agent asks how good each route is, not only whether it reaches the goal. Each "
        "route is scored on four factors, each scaled from 0 (worst) to 1 (best), and the "
        "scores are combined with weights: time 0.4, cost 0.3, traffic 0.2, distance 0.1. "
        "The route with the highest utility is chosen.",
        "This lets it trade one factor against another, for example accepting one extra "
        "minute to save Rs 65. Its weights are fixed, and it trusts its time estimates.",
    ]),
    ("Learning Agent", diagrams.learning, "agents/learning.py", [
        "This agent improves from experience. After each delivery a critic gives a feedback "
        "score (100 minus 2 per minute, minus 0.1 per rupee, minus 50 if late). The learning "
        "element stores the average feedback for each route in each situation, and the "
        "performance element picks the route with the best average.",
        "Before testing, the agent makes 600 practice deliveries, trying a random route 30% "
        "of the time so that it explores. With no experience of a situation it falls back to "
        "the fastest estimate. Through feedback it discovers the two effects that the traffic "
        "feed does not show: the toll queue on Route C at rush hour and the flooded underpass "
        "on Route B in rain.",
    ]),
    ("Hierarchical Agent", diagrams.hierarchical, "agents/hierarchical.py", [
        "This agent breaks the main goal into five tasks and completes them in order: accept "
        "order, choose route, pick up food, deliver order, confirm delivery. The high level "
        "decides what has to be done; each task has its own small method that decides how.",
        "The choose-route task is itself split into three steps: estimate the time of every "
        "route, keep the routes that meet the deadline, and pick the cheapest of those. Tasks "
        "also add their own actions when needed, such as packing the food in a waterproof "
        "bag when it rains.",
    ]),
    ("Contextual Agent", diagrams.contextual, "agents/contextual.py", [
        "This agent first collects context: time of day, weather, urgency and road alerts. "
        "It uses the context in two ways. It corrects its time estimates (a toll plaza adds "
        "about 6 minutes at rush hour; a route with a road alert is 30% slower). It also "
        "changes its weights: for an urgent order, time gets a weight of 0.7 and cost 0.05.",
        "It then scores the routes in the same way as the utility-based agent. The same "
        "route can therefore be a good choice in one context and a poor one in another.",
    ]),
]

COMPARISON_ROWS = [
    ("Simple Reflex", "Current percept only", "Fixed IF-THEN rules"),
    ("Model-Based Reflex", "Percepts plus remembered state", "Same rules, applied to the state"),
    ("Goal-Based", "State plus a goal (the deadline)", "Predicts each route, keeps those that meet the goal, takes the fastest"),
    ("Utility-Based", "State plus weights for four factors", "Scores every route, takes the highest utility"),
    ("Learning", "State plus feedback from past deliveries", "Takes the route with the best average feedback"),
    ("Hierarchical", "State plus a task list", "Works through five tasks; route = cheapest that meets the deadline"),
    ("Contextual", "State plus time of day, urgency, road alerts", "Corrects estimates and weights from context, then scores routes"),
]


# ---------------------------------------------------------------------------
# Small helpers for python-docx
# ---------------------------------------------------------------------------
def shade(cell, fill):
    properties = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:color"), "auto")
    shading.set(qn("w:fill"), fill)
    properties.append(shading)


def add_table(doc, header, rows, widths_cm, font_size=9.5):
    table = doc.add_table(rows=1, cols=len(header))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for index, text in enumerate(header):
        cell = table.rows[0].cells[index]
        cell.text = ""
        run = cell.paragraphs[0].add_run(text)
        run.bold = True
        run.font.size = Pt(font_size)
        shade(cell, HEADER_FILL)
    for row in rows:
        cells = table.add_row().cells
        for index, text in enumerate(row):
            cells[index].text = ""
            run = cells[index].paragraphs[0].add_run(str(text))
            run.font.size = Pt(font_size)
    for index, width in enumerate(widths_cm):
        table.columns[index].width = Cm(width)
        for row in table.rows:
            row.cells[index].width = Cm(width)
    doc.add_paragraph()
    return table


def add_code(doc, text, size=7.5):
    for line in text.rstrip("\n").split("\n"):
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.line_spacing = 1.0
        run = paragraph.add_run(line if line else " ")
        run.font.name = "Consolas"
        run._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
        run.font.size = Pt(size)


def page_break(doc):
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def centred(doc, text, size, bold=False, space_after=6, colour=None):
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_after = Pt(space_after)
    run = paragraph.add_run(text)
    run.font.size = Pt(size)
    run.bold = bold
    if colour:
        run.font.color.rgb = RGBColor.from_string(colour)
    return paragraph


# ---------------------------------------------------------------------------
# Sections of the report
# ---------------------------------------------------------------------------
def title_page(doc):
    for _ in range(3):
        doc.add_paragraph()
    centred(doc, "University of Central Punjab", 20, bold=True)
    centred(doc, "Faculty of IT & CS", 14)
    centred(doc, "Department of Applied Computing & Technologies", 14, space_after=40)
    centred(doc, "Agent Based Modeling", 22, bold=True, colour="2F5F8F")
    centred(doc, "Assignment No. 1", 16, bold=True, space_after=18)
    centred(doc, "Smart Food Delivery Agent", 16)
    centred(doc, "Seven agent architectures for one delivery scenario", 12, space_after=40)

    add_table(doc, ["Field", "Details"], [
        ("Course name", "Agent Based Modeling"),
        ("Assignment no.", "1"),
        ("Group member 1", "[Full name]  -  [Complete roll no.]"),
        ("Group member 2", "[Full name]  -  [Complete roll no.]"),
        ("Group member 3", "[Full name]  -  [Complete roll no.]"),
        ("Section", "[Section]"),
        ("Instructor", "[Instructor's full name]"),
        ("Submission date", "[Date]"),
    ], [5, 9], font_size=11)
    page_break(doc)


def environment_section(doc):
    doc.add_heading("1. Scenario and shared environment", level=1)
    doc.add_paragraph(
        "A rider must take one order from the restaurant to the customer. Seven different "
        "single agents solve this same problem. All of them run in one shared environment "
        "(environment.py), so any difference in the results comes from the agent's "
        "architecture and not from the problem."
    )
    doc.add_heading("Routes", level=2)
    add_table(doc, ["Route", "Distance", "Toll", "Cost (fuel + toll)", "Description"], [
        (name, f"{info['distance_km']} km", f"Rs {info['toll']}", f"Rs {route_cost(name)}", info["note"])
        for name, info in ROUTES.items()
    ], [1.5, 2, 1.8, 3.2, 7.5])

    doc.add_heading("How the environment works", level=2)
    for text in [
        "Speed depends on traffic: light 40 km/h, moderate 30 km/h, heavy 15 km/h. Rain makes every route 30% slower.",
        "Cost is Rs 15 per km for fuel, plus the toll.",
        "Estimated time is what an agent can work out from its percepts. Actual time is what really happens on the road.",
        "Two real effects are not visible in the traffic feed: Route C's toll plaza adds 6 minutes at rush hour (5 pm to 8 pm), and Route B's underpass floods in rain, making it a further 30% slower. Only an agent with experience or extra context can know about them.",
        "Each agent receives two percepts: ORDER_PLACED, then FOOD_PICKED_UP, which is the moment the route is chosen. In Case 3 the traffic feed is down at pickup, so the second percept has no traffic reading.",
    ]:
        doc.add_paragraph(text, style="List Bullet")

    doc.add_heading("Test cases", level=2)
    rows = []
    for case in TEST_CASES:
        traffic = ", ".join(f"{route} {level}" for route, level in case.traffic.items())
        notes = []
        if case.urgent:
            notes.append("urgent")
        if case.traffic_feed_drops:
            notes.append("traffic feed down at pickup")
        if case.road_alerts:
            notes.append("road alert on " + ", ".join(case.road_alerts))
        rows.append((
            f"{case.name}: {case.description}", f"{case.hour:g}h", case.weather,
            traffic, f"{case.deadline_min} min", "; ".join(notes) or "-",
        ))
    add_table(doc, ["Test case", "Time", "Weather", "Traffic", "Deadline", "Notes"],
              rows, [4.6, 1.3, 1.7, 3.9, 1.8, 2.7], font_size=9)


def agents_section(doc):
    heading = doc.add_heading("2. Agent designs and architecture diagrams", level=1)
    heading.paragraph_format.page_break_before = True
    doc.add_paragraph(
        "Every diagram follows the same basic structure: Environment -> Perception -> "
        "Decision Process -> Action -> Environment. Blue boxes are perception and action, "
        "orange boxes are the decision process, and green boxes are the component that makes "
        "that agent type different."
    )
    for number, (name, draw, source, paragraphs) in enumerate(AGENT_SECTIONS, start=1):
        heading = doc.add_heading(f"2.{number} {name}", level=2)
        heading.paragraph_format.page_break_before = number > 1
        for text in paragraphs:
            doc.add_paragraph(text)
        doc.add_picture(draw(), width=Cm(16))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        caption = centred(doc, f"Figure {number}: Architecture of the {name}. Code: {source}", 9)
        caption.runs[0].italic = True


def results_section(doc, agents, results):
    heading = doc.add_heading("3. Test results", level=1)
    heading.paragraph_format.page_break_before = True
    doc.add_paragraph(
        "All seven agents were run on the same three test cases. Estimated time is what the "
        "agent's percepts predict for its chosen route; actual time is what happened. The "
        "full program output, including each agent's reasoning, is in Appendix B."
    )
    for case in TEST_CASES:
        doc.add_heading(f"{case.name}: {case.description}", level=2)
        doc.add_paragraph(f"Deadline: {case.deadline_min} minutes.")
        rows = []
        for agent in agents:
            item = results[case.name][agent.name]
            outcome = item["outcome"]
            extra = [a for a in item["decision"].actions if not a.startswith(("ride", "select"))]
            rows.append((
                agent.name, outcome["route"], outcome["estimated_min"], outcome["actual_min"],
                "Yes" if outcome["on_time"] else "LATE", f"Rs {outcome['cost']}",
                ", ".join(extra) or "-",
            ))
        add_table(doc, ["Agent", "Route", "Est. min", "Actual min", "On time", "Cost", "Other actions"],
                  rows, [3.4, 1.3, 1.6, 1.9, 1.6, 1.6, 4.6], font_size=9)

    doc.add_heading("Learning agent before and after experience", level=2)
    untrained, trained = LearningAgent(), LearningAgent()
    trained.train()
    rows = []
    for case in TEST_CASES:
        before = evaluate(case, untrained.decide(case).route)
        after = evaluate(case, trained.decide(case).route)
        rows.append((
            case.name,
            f"Route {before['route']}: {before['actual_min']} min, Rs {before['cost']}",
            f"Route {after['route']}: {after['actual_min']} min, Rs {after['cost']}",
        ))
    add_table(doc, ["Test case", "Before (no experience)", "After 600 practice deliveries"],
              rows, [3, 6.5, 6.5])

    doc.add_heading("Summary over the three test cases", level=2)
    rows = []
    for agent in agents:
        outcomes = [results[case.name][agent.name]["outcome"] for case in TEST_CASES]
        rows.append((
            agent.name,
            "  ".join(o["route"] for o in outcomes),
            f"{sum(o['on_time'] for o in outcomes)} of {len(outcomes)}",
            f"{sum(o['actual_min'] for o in outcomes):.1f}",
            f"Rs {sum(o['cost'] for o in outcomes)}",
        ))
    add_table(doc, ["Agent", "Routes (cases 1, 2, 3)", "On time", "Total minutes", "Total cost"],
              rows, [4, 4, 2.5, 3, 2.5])


def comparison_section(doc, results):
    doc.add_heading("4. Comparison of the agents", level=1)
    rows = []
    for name, uses, decides in COMPARISON_ROWS:
        routes = "  ".join(results[case.name][name]["outcome"]["route"] for case in TEST_CASES)
        rows.append((name, uses, decides, routes))
    add_table(doc, ["Agent", "Information it uses", "How it decides", "Routes"],
              rows, [3.2, 4.4, 6.6, 1.8], font_size=9)

    points = [
        ("Case 1 (easy conditions). ",
         "Six agents chose Route A (10 minutes, Rs 75). The goal-based agent chose Route C: "
         "one minute faster but Rs 65 more expensive, because it looks only at the time goal "
         "and ignores cost."),
        ("Case 2 (heavy traffic on Route A). ",
         "Both reflex agents fired the heavy-traffic rule and took Route B. The goal-based "
         "and utility-based agents took Route C, expecting 12 minutes, but the toll queue made "
         "it 18. The learning agent (from past feedback) and the contextual agent (from knowing "
         "it was rush hour) both avoided that queue and took Route B in 15 minutes. The "
         "hierarchical agent took Route A, the cheapest route that still met the deadline "
         "(20 minutes, Rs 75). Every agent was on time; they differed in time and cost."),
        ("Case 3 (rain, urgent, traffic feed down). ",
         "The simple reflex agent had no traffic reading, so its rule could not fire; it "
         "stayed on Route A and arrived in 26 minutes, 6 minutes late. The model-based agent "
         "remembered the heavy traffic and switched to Route B, but the underpass was flooded "
         "and it arrived in 25.4 minutes, also late. Its estimate for Route B was 19.5 "
         "minutes, so its rule was sound for what it knew; it had no way to see the flood. "
         "The other five agents all chose Route C and arrived in 15.6 minutes, each for its "
         "own reason: fastest route that meets the goal, highest utility, best past feedback, "
         "cheapest route within the deadline, and best route after the road alert and "
         "urgent-order weights."),
        ("Overall. ",
         "Each step up in architecture uses more information. Memory fixes the missing-reading "
         "problem; a goal adds look-ahead; utility adds trade-offs between factors; learning "
         "and context correct the estimates themselves. The hierarchical agent differs in "
         "structure more than in route choice: it is the only one that manages the whole "
         "delivery from accepting the order to confirming it."),
    ]
    for lead, text in points:
        paragraph = doc.add_paragraph()
        paragraph.add_run(lead).bold = True
        paragraph.add_run(text)


def conclusion_section(doc):
    doc.add_heading("5. Conclusion", level=1)
    for text in [
        "The contextual agent was the most suitable for this scenario. It was on time in all "
        "three cases with the lowest total delivery time (40.6 minutes), and it was the only "
        "agent that changed its priorities for the urgent order. Food delivery is a trade-off "
        "between time, cost and reliability, and the right trade-off depends on the situation: "
        "rush hour, rain and urgency all change which route is best.",
        "The learning agent achieved exactly the same results, so the two are tied on outcome. "
        "We place the contextual agent first because it performed well from the first "
        "delivery, while the learning agent needed 600 practice deliveries and only knows the "
        "situations it has already seen. The weakness of the contextual agent is that its "
        "context knowledge was written by hand, so it is only as good as its rules and alerts.",
        "A real delivery system would combine these ideas: utility scoring as the core "
        "decision, context to adjust it, learning to discover effects nobody wrote down, and "
        "a hierarchical task structure around the whole delivery. The simple and model-based "
        "reflex agents are not suitable on their own, since both were late in the hardest case.",
        "These results come from a small simulation with three test cases, so they show how "
        "the architectures differ rather than how they would rank in a real city.",
    ]:
        doc.add_paragraph(text)


def appendices(doc):
    heading = doc.add_heading("Appendix A: Source code", level=1)
    heading.paragraph_format.page_break_before = True
    doc.add_paragraph("Python 3, standard library only. Run with: python main.py")
    for path in SOURCE_FILES:
        doc.add_heading(path, level=2)
        with open(path, encoding="utf-8") as file:
            add_code(doc, file.read())

    heading = doc.add_heading("Appendix B: Full program output", level=1)
    heading.paragraph_format.page_break_before = True
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        main.main()
    add_code(doc, buffer.getvalue(), size=6.5)


def build():
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Cm(21), Cm(29.7)  # A4
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(section, side, Cm(2.2))
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)

    agents, results = main.run_all()
    title_page(doc)
    environment_section(doc)
    agents_section(doc)
    results_section(doc, agents, results)
    comparison_section(doc, results)
    conclusion_section(doc)
    appendices(doc)
    doc.save(OUTPUT)
    print("saved", OUTPUT)


if __name__ == "__main__":
    build()
