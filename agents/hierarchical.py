"""
6. Hierarchical Agent

Breaks the main goal "deliver the order" into smaller tasks and completes
them one after another:

    Deliver order
      1. Accept order
      2. Choose route      (itself split into three smaller steps)
      3. Pick up food
      4. Deliver order
      5. Confirm delivery

The high level decides WHAT has to be done and in what order. Each task has
its own small method that decides HOW to do it.
"""

from agents.base import Decision, StatefulAgent
from environment import route_cost


class HierarchicalAgent(StatefulAgent):
    name = "Hierarchical"

    def decide(self, scenario):
        self.observe(scenario)
        self.actions = []
        self.reasoning = ["MAIN GOAL: deliver the order."]

        # High level: the ordered list of tasks.
        self.accept_order()
        route = self.choose_route()
        self.pick_up_food()
        self.deliver_order(route)
        self.confirm_delivery()

        return Decision(route, self.actions, self.reasoning)

    # --- Task 1 -----------------------------------------------------------
    def accept_order(self):
        self.reasoning.append("Task 1 - Accept order.")
        self.actions.append("accept order")
        if self.state["urgent"]:
            self.actions.append("mark order as priority")
            self.reasoning.append("  Order is urgent: marked as priority.")

    # --- Task 2 -----------------------------------------------------------
    def choose_route(self):
        self.reasoning.append("Task 2 - Choose route.")
        deadline = self.state["deadline_min"]

        # 2.1 estimate the time of every route
        times = self.estimated_times()
        shown = ", ".join(f"{r}={t:.1f} min" for r, t in times.items())
        self.reasoning.append(f"  2.1 Estimate times: {shown}.")

        # 2.2 keep the routes that meet the deadline
        on_time = [route for route, minutes in times.items() if minutes <= deadline]
        self.reasoning.append(f"  2.2 Routes within {deadline} min: {on_time or 'none'}.")

        # 2.3 pick the cheapest of those
        if on_time:
            route = min(on_time, key=route_cost)
            self.reasoning.append(
                f"  2.3 Cheapest of these: Route {route} (Rs {route_cost(route)})."
            )
        else:
            route = min(times, key=lambda r: times[r])
            self.actions.append("warn customer about delay")
            self.reasoning.append(
                f"  2.3 No route is on time: taking fastest Route {route} "
                "and warning the customer."
            )

        self.actions.append(f"select Route {route}")
        return route

    # --- Task 3 -----------------------------------------------------------
    def pick_up_food(self):
        self.reasoning.append("Task 3 - Pick up food.")
        self.actions.append("pick up food")
        if self.state["weather"] == "rain":
            self.actions.append("pack food in waterproof bag")
            self.reasoning.append("  It is raining: food packed in a waterproof bag.")

    # --- Task 4 -----------------------------------------------------------
    def deliver_order(self, route):
        self.reasoning.append(f"Task 4 - Deliver order by Route {route}.")
        self.actions.append(f"ride Route {route}")

    # --- Task 5 -----------------------------------------------------------
    def confirm_delivery(self):
        self.reasoning.append("Task 5 - Confirm delivery.")
        self.actions.append("confirm delivery")
