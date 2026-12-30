"""
environment.py - the shared Smart Food Delivery world.

Every agent is tested in this same environment, so any difference in the
results comes from the agent's architecture and not from the problem.

The environment has two sides:
  * what an agent can ESTIMATE before leaving (estimate_time)
  * what REALLY happens on the road (actual_time)
The two differ in two situations that are not visible in the traffic feed.
Only an agent with experience or extra context can know about them.
"""

from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# The city map: three routes from the restaurant to the customer
# ---------------------------------------------------------------------------
ROUTES = {
    "A": {"distance_km": 5, "toll": 0, "note": "shortest route, through the city centre"},
    "B": {"distance_km": 10, "toll": 0, "note": "ring road, has an underpass"},
    "C": {"distance_km": 6, "toll": 50, "note": "expressway with a toll plaza"},
}

DEFAULT_ROUTE = "A"  # the shortest route is the rider's normal choice

SPEED_KMH = {"light": 40, "moderate": 30, "heavy": 15}
TRAFFIC_SCORE = {"light": 1.0, "moderate": 0.5, "heavy": 0.0}  # higher is better

RAIN_SLOWDOWN = 1.3        # everything is 30% slower in rain
FUEL_COST_PER_KM = 15      # rupees

# Hidden real-world effects (not part of the estimate)
FLOOD_SLOWDOWN_B = 1.3     # Route B's underpass floods when it rains
TOLL_QUEUE_MIN_C = 6       # Route C's toll plaza has a queue at rush hour
RUSH_HOURS = range(17, 20)  # 5 pm to 8 pm


def is_rush_hour(hour):
    return int(hour) in RUSH_HOURS


def estimate_time(route, traffic_level, weather):
    """Travel time in minutes that an agent can work out from its percepts."""
    minutes = ROUTES[route]["distance_km"] / SPEED_KMH[traffic_level] * 60
    if weather == "rain":
        minutes *= RAIN_SLOWDOWN
    return minutes


def actual_time(route, traffic_level, weather, hour, noise=0.0):
    """Travel time in minutes that really happens, including hidden effects."""
    minutes = estimate_time(route, traffic_level, weather)
    if route == "B" and weather == "rain":
        minutes *= FLOOD_SLOWDOWN_B
    if route == "C" and is_rush_hour(hour):
        minutes += TOLL_QUEUE_MIN_C
    return minutes + noise


def route_cost(route):
    """Delivery cost in rupees: fuel plus toll."""
    info = ROUTES[route]
    return info["distance_km"] * FUEL_COST_PER_KM + info["toll"]


def delivery_feedback(minutes, cost, deadline_min):
    """Feedback score for a finished delivery (used by the learning agent).

    Faster and cheaper deliveries score higher; a late delivery loses 50.
    """
    score = 100 - 2 * minutes - 0.1 * cost
    if minutes > deadline_min:
        score -= 50
    return score


# ---------------------------------------------------------------------------
# Scenarios (the three test cases)
# ---------------------------------------------------------------------------
@dataclass
class Scenario:
    name: str
    description: str
    hour: float                 # time of day, 24-hour clock
    weather: str                # "clear" or "rain"
    traffic: dict               # route -> "light" / "moderate" / "heavy"
    urgent: bool
    deadline_min: float         # minutes allowed for the trip
    traffic_feed_drops: bool = False   # True: no traffic reading at pickup
    road_alerts: dict = field(default_factory=dict)  # route -> alert text

    def percepts(self):
        """The two percepts every agent receives, in order.

        1. ORDER_PLACED   - full information
        2. FOOD_PICKED_UP - the moment the route must be chosen. In case 3
           the traffic feed is down, so this percept has no traffic reading.
        """
        first = {
            "event": "ORDER_PLACED",
            "traffic": dict(self.traffic),
            "weather": self.weather,
            "urgent": self.urgent,
            "deadline_min": self.deadline_min,
        }
        second = dict(first)
        second["event"] = "FOOD_PICKED_UP"
        if self.traffic_feed_drops:
            second["traffic"] = None
        return [first, second]

    def context(self):
        """Extra context sources, used only by the contextual agent."""
        return {
            "hour": self.hour,
            "weather": self.weather,
            "urgent": self.urgent,
            "road_alerts": dict(self.road_alerts),
        }


TEST_CASES = [
    Scenario(
        name="Case 1",
        description="Normal traffic and good weather",
        hour=14, weather="clear",
        traffic={"A": "moderate", "B": "light", "C": "light"},
        urgent=False, deadline_min=30,
    ),
    Scenario(
        name="Case 2",
        description="Heavy traffic with multiple available routes",
        hour=18.5, weather="clear",
        traffic={"A": "heavy", "B": "light", "C": "moderate"},
        urgent=False, deadline_min=25,
    ),
    Scenario(
        name="Case 3",
        description="Heavy traffic, rain, and an urgent delivery",
        hour=21, weather="rain",
        traffic={"A": "heavy", "B": "light", "C": "moderate"},
        urgent=True, deadline_min=20,
        traffic_feed_drops=True,
        road_alerts={"B": "underpass waterlogged"},
    ),
]


def evaluate(scenario, route):
    """Score a chosen route against what really happens in the scenario."""
    level = scenario.traffic[route]
    estimated = estimate_time(route, level, scenario.weather)
    actual = actual_time(route, level, scenario.weather, scenario.hour)
    return {
        "route": route,
        "estimated_min": round(estimated, 1),
        "actual_min": round(actual, 1),
        "deadline_min": scenario.deadline_min,
        "on_time": actual <= scenario.deadline_min,
        "cost": route_cost(route),
    }
