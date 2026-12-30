"""
7. Contextual Agent

Collects CONTEXT around the order (time of day, weather, urgency, road
alerts) and uses it in two ways:

  1. to correct its time estimates (a toll plaza is slow at rush hour, a
     waterlogged road is slow in rain);
  2. to change what matters most (an urgent order makes time far more
     important than cost).

The same route can therefore be a good choice in one context and a bad
choice in another.
"""

from agents.base import Decision, StatefulAgent
from agents.utility_based import DEFAULT_WEIGHTS, score_routes
from environment import ROUTES, is_rush_hour

URGENT_WEIGHTS = {"time": 0.7, "distance": 0.05, "traffic": 0.2, "cost": 0.05}

# What the agent knows about how context changes travel time.
RUSH_HOUR_TOLL_QUEUE_MIN = 6
ROAD_ALERT_SLOWDOWN = 1.3


class ContextualAgent(StatefulAgent):
    name = "Contextual"

    def decide(self, scenario):
        self.observe(scenario)

        # Step 1: collect context.
        context = scenario.context()
        rush_hour = is_rush_hour(context["hour"])
        reasoning = [
            f"CONTEXT: hour {context['hour']}, "
            f"{'rush hour' if rush_hour else 'not rush hour'}, "
            f"weather {context['weather']}, "
            f"{'urgent' if context['urgent'] else 'standard'} order, "
            f"road alerts {context['road_alerts'] or 'none'}."
        ]

        # Step 2: use context to correct the time estimates.
        times = self.estimated_times()
        for route in ROUTES:
            if rush_hour and ROUTES[route]["toll"] > 0:
                times[route] += RUSH_HOUR_TOLL_QUEUE_MIN
                reasoning.append(
                    f"Rush hour: expect a toll plaza queue on Route {route}, "
                    f"+{RUSH_HOUR_TOLL_QUEUE_MIN} min -> {times[route]:.1f} min."
                )
            if route in context["road_alerts"]:
                times[route] *= ROAD_ALERT_SLOWDOWN
                reasoning.append(
                    f"Road alert on Route {route} ({context['road_alerts'][route]}): "
                    f"estimate raised to {times[route]:.1f} min."
                )

        # Step 3: use context to choose the weights.
        if context["urgent"]:
            weights = URGENT_WEIGHTS
            reasoning.append(f"Urgent order: time matters most. Weights: {weights}")
        else:
            weights = DEFAULT_WEIGHTS
            reasoning.append(f"Standard order: balanced weights. Weights: {weights}")

        # Step 4: score the routes with the adjusted times and weights.
        utilities, _ = score_routes(times, self.state["traffic"], weights)
        for route in ROUTES:
            reasoning.append(
                f"Route {route}: adjusted time {times[route]:.1f} min "
                f"-> utility {utilities[route]:.3f}"
            )
        route = max(utilities, key=lambda r: utilities[r])
        reasoning.append(f"Route {route} is the best choice in this context.")

        # Context also shapes the actions around the ride.
        actions = []
        if context["weather"] == "rain":
            actions.append("pack food in waterproof bag")
        if context["urgent"]:
            actions.append("send live ETA to customer")
        actions.append(f"ride Route {route}")
        return Decision(route, actions, reasoning)
