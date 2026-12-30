"""
5. Learning Agent

Improves its decisions from experience. After every delivery it receives a
feedback score (fast, cheap, on time = high score) and stores the average
score for that route in that situation. Next time it meets the same
situation it picks the route with the best average.

Parts of a learning agent, and where they are in this file:
  performance element - decide()   chooses the route
  critic              - delivery_feedback() in environment.py scores the result
  learning element    - learn()    updates the stored averages
  problem generator   - the random exploration inside train()
"""

import random

from agents.base import Decision, StatefulAgent
from environment import (
    ROUTES, TEST_CASES, actual_time, delivery_feedback, route_cost,
)


class LearningAgent(StatefulAgent):
    name = "Learning"

    def __init__(self):
        super().__init__()
        # experience[(situation, route)] = [total feedback, number of deliveries]
        self.experience = {}

    def situation(self):
        """A label for the kind of situation the agent is in."""
        traffic = tuple(sorted(self.state["traffic"].items()))
        return (self.state["weather"], traffic)

    def average_feedback(self, situation, route):
        total, count = self.experience.get((situation, route), (0.0, 0))
        return total / count if count else None

    def learn(self, situation, route, feedback):
        """Learning element: add one delivery result to the experience."""
        total, count = self.experience.get((situation, route), (0.0, 0))
        self.experience[(situation, route)] = [total + feedback, count + 1]

    def train(self, episodes=600, explore=0.3, seed=42):
        """Build up previous delivery experience by making practice deliveries.

        With probability `explore` the agent tries a random route, otherwise
        it uses the best route it knows so far.
        """
        rng = random.Random(seed)
        for _ in range(episodes):
            scenario = rng.choice(TEST_CASES)
            self.observe(scenario)
            situation = self.situation()

            if rng.random() < explore:
                route = rng.choice(list(ROUTES))
            else:
                route = self.best_known_route(situation)

            # Real deliveries vary a little, so add up to one minute either way.
            minutes = actual_time(
                route, scenario.traffic[route], scenario.weather, scenario.hour,
                noise=rng.uniform(-1, 1),
            )
            feedback = delivery_feedback(minutes, route_cost(route), scenario.deadline_min)
            self.learn(situation, route, feedback)

    def best_known_route(self, situation):
        """Best route from experience; fastest estimate if nothing is known."""
        known = {}
        for route in ROUTES:
            average = self.average_feedback(situation, route)
            if average is not None:
                known[route] = average
        if known:
            return max(known, key=lambda r: known[r])
        times = self.estimated_times()
        return min(times, key=lambda r: times[r])

    def decide(self, scenario):
        self.observe(scenario)
        situation = self.situation()
        reasoning = []

        if not any(self.average_feedback(situation, r) is not None for r in ROUTES):
            route = self.best_known_route(situation)
            reasoning.append(
                "No experience of this situation yet. "
                f"Falling back to the fastest estimate: Route {route}."
            )
        else:
            for route in ROUTES:
                average = self.average_feedback(situation, route)
                count = self.experience.get((situation, route), (0, 0))[1]
                if average is None:
                    reasoning.append(f"Route {route}: never tried in this situation.")
                else:
                    reasoning.append(
                        f"Route {route}: average feedback {average:.1f} "
                        f"from {count} past deliveries."
                    )
            route = self.best_known_route(situation)
            reasoning.append(f"Route {route} has the best average feedback.")

        return Decision(route, [f"ride Route {route}"], reasoning)
