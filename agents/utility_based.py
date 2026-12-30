"""
4. Utility-Based Agent

Does not just ask "does this route reach the goal?" but "HOW GOOD is this
route?". Each route gets a utility score from four factors (delivery time,
distance, traffic and cost) and the route with the highest utility wins.
"""

from agents.base import Decision, StatefulAgent
from environment import ROUTES, TRAFFIC_SCORE, route_cost

# How much each factor matters. The weights add up to 1.
DEFAULT_WEIGHTS = {"time": 0.4, "distance": 0.1, "traffic": 0.2, "cost": 0.3}


def normalise_lower_is_better(values):
    """Scale values to 0..1 where the smallest value gets 1 (best)."""
    low, high = min(values.values()), max(values.values())
    if high == low:
        return {key: 1.0 for key in values}
    return {key: (high - value) / (high - low) for key, value in values.items()}


def score_routes(times, traffic, weights):
    """Return {route: utility} and the per-factor scores behind it."""
    time_score = normalise_lower_is_better(times)
    distance_score = normalise_lower_is_better(
        {route: ROUTES[route]["distance_km"] for route in ROUTES}
    )
    cost_score = normalise_lower_is_better({route: route_cost(route) for route in ROUTES})

    utilities, details = {}, {}
    for route in ROUTES:
        parts = {
            "time": time_score[route],
            "distance": distance_score[route],
            "traffic": TRAFFIC_SCORE[traffic[route]],
            "cost": cost_score[route],
        }
        utilities[route] = sum(weights[factor] * parts[factor] for factor in parts)
        details[route] = parts
    return utilities, details


class UtilityBasedAgent(StatefulAgent):
    name = "Utility-Based"

    def decide(self, scenario):
        self.observe(scenario)
        times = self.estimated_times()
        utilities, details = score_routes(times, self.state["traffic"], DEFAULT_WEIGHTS)

        reasoning = [f"Weights: {DEFAULT_WEIGHTS}"]
        for route in ROUTES:
            parts = details[route]
            reasoning.append(
                f"Route {route}: time {times[route]:.1f} min ({parts['time']:.2f}), "
                f"distance ({parts['distance']:.2f}), traffic ({parts['traffic']:.2f}), "
                f"cost Rs {route_cost(route)} ({parts['cost']:.2f}) "
                f"-> utility {utilities[route]:.3f}"
            )

        route = max(utilities, key=lambda r: utilities[r])
        reasoning.append(f"Route {route} has the highest utility.")
        return Decision(route, [f"ride Route {route}"], reasoning)
