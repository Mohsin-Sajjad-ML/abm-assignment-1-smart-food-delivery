"""
1. Simple Reflex Agent

Acts on the CURRENT percept only, using fixed IF-THEN rules.
It has no memory: if the current percept is missing a reading, the rule that
needs that reading simply cannot fire.
"""

from agents.base import Decision
from environment import DEFAULT_ROUTE


class SimpleReflexAgent:
    name = "Simple Reflex"

    def decide(self, scenario):
        # Only the latest percept is used. Earlier percepts are forgotten.
        percept = scenario.percepts()[-1]
        traffic = percept["traffic"]

        route = DEFAULT_ROUTE
        actions = []
        reasoning = [f"Using only the current percept ({percept['event']})."]

        # Rule 1: IF traffic on the default route is heavy THEN take the
        #         alternative route that has light traffic.
        if traffic is None:
            reasoning.append(
                "No traffic reading in this percept, so the traffic rule cannot fire. "
                f"Staying on default Route {DEFAULT_ROUTE}."
            )
        elif traffic[DEFAULT_ROUTE] == "heavy":
            for candidate, level in traffic.items():
                if level == "light":
                    route = candidate
                    break
            reasoning.append(
                f"RULE: traffic on Route {DEFAULT_ROUTE} is heavy -> take alternative Route {route}."
            )
        else:
            reasoning.append(
                f"Traffic on Route {DEFAULT_ROUTE} is {traffic[DEFAULT_ROUTE]}, "
                "no rule fires. Taking the default route."
            )

        # Rule 2: IF it is raining THEN use the rain cover.
        if percept["weather"] == "rain":
            actions.append("use rain cover")
            reasoning.append("RULE: raining -> use rain cover.")

        # Rule 3: IF the order is urgent THEN mark it as priority.
        if percept["urgent"]:
            actions.append("mark order as priority")
            reasoning.append("RULE: urgent order -> mark as priority.")

        actions.append(f"ride Route {route}")
        return Decision(route, actions, reasoning)
