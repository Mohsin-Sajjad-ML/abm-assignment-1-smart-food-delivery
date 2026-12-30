"""
app.py - interactive web demo for the seven delivery agents.

Usage:  python app.py
Then open http://127.0.0.1:8000 (the browser opens by itself).

The page sends the chosen conditions to this server, which runs the real
agents from the agents/ folder and sends back their decisions. Nothing is
re-implemented in the browser. Standard library only.
"""

import json
import os
import random
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

import main
from agents import LearningAgent
from environment import (
    ROUTES, TEST_CASES, Scenario, actual_time, delivery_feedback, evaluate,
    is_rush_hour, route_cost,
)

HOST, PORT = "127.0.0.1", 8000
HERE = os.path.dirname(os.path.abspath(__file__))

DIAGRAMS = {
    "Simple Reflex": "1_simple_reflex.png",
    "Model-Based Reflex": "2_model_based_reflex.png",
    "Goal-Based": "3_goal_based.png",
    "Utility-Based": "4_utility_based.png",
    "Learning": "5_learning.png",
    "Hierarchical": "6_hierarchical.png",
    "Contextual": "7_contextual.png",
}

LEVELS = ("light", "moderate", "heavy")

# The agents live for as long as the server runs, so the learning agent
# keeps what it learns from the "practice" button.
agents = main.build_agents()


def learner():
    return next(agent for agent in agents if isinstance(agent, LearningAgent))


def reset_learner():
    fresh = LearningAgent()
    fresh.train()
    agents[agents.index(learner())] = fresh


def scenario_from(data):
    """Build a Scenario from the page's controls, checking every value."""
    traffic = data.get("traffic", {})
    if set(traffic) != set(ROUTES) or any(level not in LEVELS for level in traffic.values()):
        raise ValueError("traffic must give light, moderate or heavy for routes A, B and C")
    if data.get("weather") not in ("clear", "rain"):
        raise ValueError("weather must be clear or rain")
    hour = float(data.get("hour", 12))
    deadline = float(data.get("deadline_min", 30))
    if not 0 <= hour < 24 or not 5 <= deadline <= 90:
        raise ValueError("hour must be 0-24 and deadline 5-90 minutes")
    return Scenario(
        name="Custom",
        description="Conditions set in the web demo",
        hour=hour,
        weather=data["weather"],
        traffic={route: traffic[route] for route in ROUTES},
        urgent=bool(data.get("urgent")),
        deadline_min=deadline,
        traffic_feed_drops=bool(data.get("traffic_feed_drops")),
        road_alerts={"B": "underpass waterlogged"} if data.get("road_alert_b") else {},
    )


def hidden_effect(scenario, route):
    """Describe the real-world effect on a route that the estimate misses."""
    if route == "B" and scenario.weather == "rain":
        return "Underpass flooded"
    if route == "C" and is_rush_hour(scenario.hour):
        return "Toll queue +6 min"
    return ""


def run(scenario):
    """Run every agent on the scenario and package the results as JSON data."""
    routes = []
    for name, info in ROUTES.items():
        outcome = evaluate(scenario, name)
        routes.append({
            "route": name,
            "distance_km": info["distance_km"],
            "toll": info["toll"],
            "note": info["note"],
            "traffic": scenario.traffic[name],
            "cost": outcome["cost"],
            "estimated_min": outcome["estimated_min"],
            "actual_min": outcome["actual_min"],
            "on_time": outcome["on_time"],
            "hidden_effect": hidden_effect(scenario, name),
        })

    decisions = []
    for agent in agents:
        decision = agent.decide(scenario)
        decisions.append({
            "name": agent.name,
            "route": decision.route,
            "actions": decision.actions,
            "reasoning": decision.reasoning,
            "outcome": evaluate(scenario, decision.route),
        })

    experience = learner().experience
    return {
        "routes": routes,
        "agents": decisions,
        "rush_hour": is_rush_hour(scenario.hour),
        "deadline_min": scenario.deadline_min,
        "learning_deliveries": sum(count for _, count in experience.values()),
    }


def practice(scenario, episodes=20, explore=0.3):
    """Let the learning agent make practice deliveries in this scenario."""
    agent = learner()
    for _ in range(episodes):
        agent.observe(scenario)
        situation = agent.situation()
        if random.random() < explore:
            route = random.choice(list(ROUTES))
        else:
            route = agent.best_known_route(situation)
        minutes = actual_time(
            route, scenario.traffic[route], scenario.weather, scenario.hour,
            noise=random.uniform(-1, 1),
        )
        feedback = delivery_feedback(minutes, route_cost(route), scenario.deadline_min)
        agent.learn(situation, route, feedback)


def presets():
    return [
        {
            "name": case.name,
            "description": case.description,
            "hour": case.hour,
            "weather": case.weather,
            "traffic": case.traffic,
            "urgent": case.urgent,
            "deadline_min": case.deadline_min,
            "traffic_feed_drops": case.traffic_feed_drops,
            "road_alert_b": "B" in case.road_alerts,
        }
        for case in TEST_CASES
    ]


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, data, status=200):
        self.send(status, json.dumps(data).encode("utf-8"), "application/json")

    def send_file(self, path, content_type):
        with open(path, "rb") as file:
            self.send(200, file.read(), content_type)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/":
            self.send_file(os.path.join(HERE, "ui", "index.html"), "text/html; charset=utf-8")
        elif path == "/api/presets":
            self.send_json({"presets": presets(), "diagrams": DIAGRAMS})
        elif path.startswith("/diagrams/") and path[len("/diagrams/"):] in DIAGRAMS.values():
            self.send_file(os.path.join(HERE, "diagrams", path[len("/diagrams/"):]), "image/png")
        else:
            self.send_json({"error": "not found"}, 404)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length) or b"{}")
            if self.path == "/api/reset":
                reset_learner()
            scenario = scenario_from(data)
            if self.path == "/api/practice":
                practice(scenario)
            elif self.path not in ("/api/run", "/api/reset"):
                self.send_json({"error": "not found"}, 404)
                return
            self.send_json(run(scenario))
        except (ValueError, KeyError, TypeError) as error:
            self.send_json({"error": str(error)}, 400)

    def log_message(self, *args):
        pass  # keep the terminal quiet


if __name__ == "__main__":
    server = HTTPServer((HOST, PORT), Handler)
    url = f"http://{HOST}:{PORT}"
    print(f"Smart Food Delivery demo running at {url}")
    print("Press Ctrl+C to stop.")
    if "--no-browser" not in sys.argv:
        threading.Timer(0.5, webbrowser.open, args=[url]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
