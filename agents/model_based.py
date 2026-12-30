"""
2. Model-Based Reflex Agent

Uses the same kind of IF-THEN rules as the simple reflex agent, but applies
them to an INTERNAL STATE instead of the raw percept. The state remembers the
last known traffic, weather, order status and current route, so the agent can
still act sensibly when a percept is incomplete.
"""

from agents.base import Decision, StatefulAgent
from environment import DEFAULT_ROUTE


class ModelBasedReflexAgent(StatefulAgent):
    name = "Model-Based Reflex"

    def decide(self, scenario):
        self.reset()
        reasoning = []

        # Update the internal state from every percept, in order.
        for percept in scenario.percepts():
            self.update_state(percept)
            if percept["traffic"] is None:
                reasoning.append(
                    f"{percept['event']}: no traffic reading, keeping the last known "
                    f"traffic from memory {self.state['traffic']}."
                )
            else:
                reasoning.append(f"{percept['event']}: state updated.")

        traffic = self.state["traffic"]
        route = DEFAULT_ROUTE
        actions = []

        # The same rules as the simple reflex agent, applied to the state.
        if traffic[DEFAULT_ROUTE] == "heavy":
            for candidate, level in traffic.items():
                if level == "light":
                    route = candidate
                    break
            reasoning.append(
                f"RULE: state says Route {DEFAULT_ROUTE} is heavy -> take alternative Route {route}."
            )
        else:
            reasoning.append(
                f"State says Route {DEFAULT_ROUTE} is {traffic[DEFAULT_ROUTE]}, "
                "taking the default route."
            )

        if self.state["weather"] == "rain":
            actions.append("use rain cover")
            reasoning.append("RULE: raining -> use rain cover.")

        if self.state["urgent"]:
            actions.append("mark order as priority")
            reasoning.append("RULE: urgent order -> mark as priority.")

        self.state["current_route"] = route
        self.state["order_status"] = "OUT_FOR_DELIVERY"
        actions.append(f"ride Route {route}")
        reasoning.append(f"Final state: {self.state}")
        return Decision(route, actions, reasoning)
