"""
3. Goal-Based Agent

Has an explicit GOAL: deliver the order within the required time.
It predicts the result of each possible action (route) and keeps only the
ones that achieve the goal. It cares about the goal and nothing else, so it
does not look at cost.
"""

from agents.base import Decision, StatefulAgent


class GoalBasedAgent(StatefulAgent):
    name = "Goal-Based"

    def decide(self, scenario):
        self.observe(scenario)
        deadline = self.state["deadline_min"]
        times = self.estimated_times()

        reasoning = [f"GOAL: deliver within {deadline} minutes."]
        achieves_goal = []
        for route, minutes in times.items():
            ok = minutes <= deadline
            if ok:
                achieves_goal.append(route)
            reasoning.append(
                f"Route {route}: predicted {minutes:.1f} min -> "
                f"{'achieves the goal' if ok else 'misses the goal'}."
            )

        if achieves_goal:
            # Take the route that reaches the goal with the most time to spare.
            route = min(achieves_goal, key=lambda r: times[r])
            reasoning.append(
                f"Routes that achieve the goal: {achieves_goal}. "
                f"Choosing Route {route}, which has the largest safety margin."
            )
        else:
            route = min(times, key=lambda r: times[r])
            reasoning.append(
                f"No route achieves the goal. Choosing Route {route}, the closest to it."
            )

        actions = [f"ride Route {route}"]
        return Decision(route, actions, reasoning)
