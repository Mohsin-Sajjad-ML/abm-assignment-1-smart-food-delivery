"""
base.py - pieces shared by the agents.

Decision      : what every agent returns (route, actions, reasoning).
StatefulAgent : keeps an internal state that is updated from each percept.
                Agents 2 to 7 build on it; the simple reflex agent does not.
"""

from dataclasses import dataclass, field

from environment import ROUTES, estimate_time


@dataclass
class Decision:
    route: str
    actions: list = field(default_factory=list)    # things the agent does
    reasoning: list = field(default_factory=list)  # why it chose them


class StatefulAgent:
    """An agent with a memory of the world (internal state)."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.state = {
            "order_status": "NONE",
            "current_route": None,
            "traffic": {},       # last known traffic on each route
            "weather": None,
            "urgent": False,
            "deadline_min": None,
        }

    def update_state(self, percept):
        """Merge a new percept into the state, keeping old values when the
        percept has no reading for something."""
        self.state["order_status"] = percept["event"]
        if percept.get("traffic") is not None:
            self.state["traffic"] = dict(percept["traffic"])
        if percept.get("weather") is not None:
            self.state["weather"] = percept["weather"]
        self.state["urgent"] = percept["urgent"]
        self.state["deadline_min"] = percept["deadline_min"]

    def observe(self, scenario):
        """Read every percept of the scenario into the state."""
        self.reset()
        for percept in scenario.percepts():
            self.update_state(percept)

    def estimated_times(self):
        """Estimated minutes for each route, from the internal state."""
        return {
            route: estimate_time(route, self.state["traffic"][route], self.state["weather"])
            for route in ROUTES
        }
