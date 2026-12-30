"""
diagrams.py - draw one architecture diagram per agent type.

Usage:  python diagrams.py
Saves seven PNG files in the diagrams/ folder.

Every diagram has the same basic structure
    Environment -> Perception -> Decision Process -> Action -> Environment
and adds the component that makes that agent type different.
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT_DIR = "diagrams"

COLOURS = {
    "io": ("#DCE9F7", "#2F5F8F"),        # perception and action
    "decision": ("#FCE8CF", "#B5651D"),  # decision process
    "special": ("#DDF0DC", "#3B7A3B"),   # the component special to this agent
    "env": ("#E6E6E6", "#555555"),       # environment
}

ROW_Y, ROW_H = 3.0, 1.4      # main row: perception -> decision -> action
UPPER_Y, UPPER_H = 5.3, 1.3  # upper row: the extra component(s)


class Diagram:
    def __init__(self, title):
        self.fig, self.ax = plt.subplots(figsize=(12, 7))
        self.ax.set_xlim(0, 12)
        self.ax.set_ylim(0, 7.6)
        self.ax.axis("off")
        self.ax.set_title(title, fontsize=15, fontweight="bold", pad=8)
        self.boxes = {}

        # The agent boundary and the environment below it.
        self.ax.add_patch(FancyBboxPatch(
            (0.2, 1.9), 11.6, 4.9, boxstyle="round,pad=0.02,rounding_size=0.15",
            fill=False, edgecolor="#888888", linestyle="--", linewidth=1.5,
        ))
        self.ax.text(0.4, 6.55, "AGENT", fontsize=10, color="#666666", fontweight="bold")
        self.box("env", 6.0, 0.8, 11.6, 0.9,
                 "Environment  (roads, traffic, weather, customer, order)", "env")

    def box(self, name, cx, cy, w, h, text, kind):
        face, edge = COLOURS[kind]
        self.ax.add_patch(FancyBboxPatch(
            (cx - w / 2, cy - h / 2), w, h,
            boxstyle="round,pad=0.02,rounding_size=0.12",
            facecolor=face, edgecolor=edge, linewidth=1.6,
        ))
        self.ax.text(cx, cy, text, ha="center", va="center", fontsize=9.5)
        self.boxes[name] = (cx, cy, w, h)

    def row(self, items):
        """Place the main row of boxes evenly. items = [(name, text, kind)]."""
        gap = 0.55
        width = (11.0 - gap * (len(items) - 1)) / len(items)
        for index, (name, text, kind) in enumerate(items):
            cx = 0.5 + width / 2 + index * (width + gap)
            self.box(name, cx, ROW_Y, width, ROW_H, text, kind)
        # Arrows along the row and to/from the environment.
        names = [item[0] for item in items]
        for left, right in zip(names, names[1:]):
            self.arrow(left, right)
        first, last = self.boxes[names[0]], self.boxes[names[-1]]
        self.line((first[0], 1.25), (first[0], ROW_Y - ROW_H / 2), "percepts")
        self.line((last[0], ROW_Y - ROW_H / 2), (last[0], 1.25), "actions")

    def above(self, name, target, text, kind="special", width=None):
        """Place a box in the upper row directly above `target`."""
        cx, _, w, _ = self.boxes[target]
        self.box(name, cx, UPPER_Y, width or w, UPPER_H, text, kind)

    def edge_point(self, name, towards):
        """Point on the border of box `name` on the line towards `towards`."""
        cx, cy, w, h = self.boxes[name]
        dx, dy = towards[0] - cx, towards[1] - cy
        scale = min(
            (w / 2) / abs(dx) if dx else float("inf"),
            (h / 2) / abs(dy) if dy else float("inf"),
        )
        return (cx + dx * scale, cy + dy * scale)

    def arrow(self, start, end, label=None, label_offset=(0, 0.18)):
        a, b = self.boxes[start], self.boxes[end]
        self.line(self.edge_point(start, b[:2]), self.edge_point(end, a[:2]),
                  label, label_offset)

    def line(self, p1, p2, label=None, label_offset=(0.1, 0)):
        self.ax.annotate(
            "", xy=p2, xytext=p1,
            arrowprops=dict(arrowstyle="-|>", color="#333333", linewidth=1.6,
                            shrinkA=2, shrinkB=2),
        )
        if label:
            mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
            vertical = abs(p1[0] - p2[0]) < 0.01
            self.ax.text(
                mx + label_offset[0], my + label_offset[1], label, fontsize=8.5,
                color="#333333", style="italic",
                ha="left" if vertical else "center", va="center",
            )

    def save(self, filename):
        os.makedirs(OUT_DIR, exist_ok=True)
        path = os.path.join(OUT_DIR, filename)
        self.fig.savefig(path, dpi=160, bbox_inches="tight", facecolor="white")
        plt.close(self.fig)
        return path


PERCEPTION = ("perception", "Perception\n(sensors)\n\ntraffic, weather,\norder details", "io")
ACTION = ("action", "Action\n(actuators)\n\nride chosen route", "io")
STATE = ("state", "Internal State\n\nroute, traffic,\nweather,\norder status", "special")


def simple_reflex():
    d = Diagram("1. Simple Reflex Agent")
    d.row([
        PERCEPTION,
        ("rules", "Condition-Action Rules (IF-THEN)\n"
                  "IF traffic is heavy\nTHEN take alternative route\n"
                  "IF raining THEN use rain cover\n"
                  "IF urgent THEN mark as priority", "decision"),
        ACTION,
    ])
    d.ax.text(6.0, 5.3, "No memory: only the current percept is used",
              ha="center", fontsize=10, color="#666666", style="italic")
    return d.save("1_simple_reflex.png")


def model_based():
    d = Diagram("2. Model-Based Reflex Agent")
    d.row([
        PERCEPTION,
        STATE,
        ("rules", "Condition-Action Rules\n(IF-THEN)\n\napplied to the state,\nnot the raw percept", "decision"),
        ACTION,
    ])
    d.above("model", "state", "World Model\n\nkeep the last known value\nwhen a reading is missing", width=3.2)
    d.arrow("model", "state", "updates", (0.1, 0))
    return d.save("2_model_based_reflex.png")


def goal_based():
    d = Diagram("3. Goal-Based Agent")
    d.row([
        PERCEPTION,
        STATE,
        ("predict", "Predict\n\nestimated time\nof each route", "decision"),
        ("test", "Goal Test\n\nestimated time\n<= deadline ?", "decision"),
        ACTION,
    ])
    d.above("goal", "test", "Goal\n\ndeliver the order within\nthe required time", width=3.0)
    d.arrow("goal", "test", "compare with", (0.1, 0))
    return d.save("3_goal_based.png")


def utility_based():
    d = Diagram("4. Utility-Based Agent")
    d.row([
        PERCEPTION,
        STATE,
        ("predict", "Predict\n\ntime, distance,\ntraffic, cost\nof each route", "decision"),
        ("utility", "Utility Function\n\nscore each route,\npick the highest", "decision"),
        ACTION,
    ])
    d.above("weights", "utility", "Weights\n\ntime 0.4, cost 0.3,\ntraffic 0.2, distance 0.1", width=3.0)
    d.arrow("weights", "utility", "how much each\nfactor matters", (0.1, 0))
    return d.save("4_utility_based.png")


def learning():
    d = Diagram("5. Learning Agent")
    d.row([
        PERCEPTION,
        ("performance", "Performance Element\n\nchoose the route with the best\naverage feedback in this situation", "decision"),
        ACTION,
    ])
    d.above("generator", "perception", "Problem Generator\n\nsometimes try\na different route")
    d.above("learner", "performance", "Learning Element\n\nupdate the average feedback\nof each route in each situation")
    d.above("critic", "action", "Critic\n\nfeedback score for the\ndelivery: time, cost, late?")
    d.arrow("action", "critic", "delivery result", (0.1, 0))
    d.arrow("critic", "learner")
    d.arrow("learner", "performance", "improved knowledge", (0.1, 0))
    d.arrow("generator", "performance", "explore", (0.35, 0.2))
    return d.save("5_learning.png")


def hierarchical():
    d = Diagram("6. Hierarchical Agent")
    d.row([
        PERCEPTION,
        STATE,
        ("planner", "High-Level Planner\n\nMain goal:\ndeliver the order", "decision"),
        ACTION,
    ])
    # The five subtasks, in order, across the upper row.
    tasks = [
        ("t1", "1. Accept\norder"),
        ("t2", "2. Choose\nroute"),
        ("t3", "3. Pick up\nfood"),
        ("t4", "4. Deliver\norder"),
        ("t5", "5. Confirm\ndelivery"),
    ]
    width, gap = 1.75, 0.45
    for index, (name, text) in enumerate(tasks):
        d.box(name, 0.7 + width / 2 + index * (width + gap), UPPER_Y, width, 1.0, text, "special")
    for (left, _), (right, _) in zip(tasks, tasks[1:]):
        d.arrow(left, right)
    d.ax.text(6.0, 6.2, "Subgoals (each one has its own small decision procedure)",
              ha="center", fontsize=9.5, color="#3B7A3B", style="italic")
    d.arrow("planner", "t3", "splits goal\ninto tasks", (-0.75, 0))
    d.arrow("t5", "action", "task actions", (0.8, 0))
    return d.save("6_hierarchical.png")


def contextual():
    d = Diagram("7. Contextual Agent")
    d.row([
        PERCEPTION,
        ("context", "Context Model\n\ncorrect time estimates,\nchoose the weights", "decision"),
        ("utility", "Utility Scoring\n\npick the best route\nfor this context", "decision"),
        ACTION,
    ])
    d.above("sources", "context",
            "Context Collector\n\ntime of day, weather,\nurgency, road alerts", width=3.2)
    d.arrow("sources", "context", "context", (0.1, 0))
    d.arrow("perception", "sources", "collect", (-0.45, 0.1))
    return d.save("7_contextual.png")


ALL_DIAGRAMS = [
    simple_reflex, model_based, goal_based, utility_based,
    learning, hierarchical, contextual,
]


if __name__ == "__main__":
    for draw in ALL_DIAGRAMS:
        print("saved", draw())
