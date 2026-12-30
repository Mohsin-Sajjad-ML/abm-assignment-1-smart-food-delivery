"""
main.py - run all seven agents on the three test cases.

Usage:  python main.py
Prints every agent's reasoning and a comparison table, and saves the same
text to results.txt.
"""

from agents import (
    SimpleReflexAgent, ModelBasedReflexAgent, GoalBasedAgent, UtilityBasedAgent,
    LearningAgent, HierarchicalAgent, ContextualAgent,
)
from environment import ROUTES, TEST_CASES, evaluate, route_cost

LINE = "=" * 78


def build_agents():
    learning_agent = LearningAgent()
    learning_agent.train()  # previous delivery experience
    return [
        SimpleReflexAgent(),
        ModelBasedReflexAgent(),
        GoalBasedAgent(),
        UtilityBasedAgent(),
        learning_agent,
        HierarchicalAgent(),
        ContextualAgent(),
    ]


def run_all():
    """Run every agent on every test case.

    Returns (agents, results) where results[case name][agent name] holds the
    decision and its outcome.
    """
    agents = build_agents()
    results = {}
    for scenario in TEST_CASES:
        results[scenario.name] = {}
        for agent in agents:
            decision = agent.decide(scenario)
            outcome = evaluate(scenario, decision.route)
            results[scenario.name][agent.name] = {"decision": decision, "outcome": outcome}
    return agents, results


def describe_scenario(scenario):
    lines = [
        LINE,
        f"{scenario.name}: {scenario.description}",
        LINE,
        f"Time {scenario.hour}h | weather {scenario.weather} | "
        f"{'URGENT' if scenario.urgent else 'standard'} order | "
        f"deadline {scenario.deadline_min} min",
    ]
    for route, info in ROUTES.items():
        lines.append(
            f"  Route {route}: {info['distance_km']} km, {scenario.traffic[route]} traffic, "
            f"cost Rs {route_cost(route)} ({info['note']})"
        )
    if scenario.traffic_feed_drops:
        lines.append("  Note: the traffic feed is down when the food is picked up.")
    return lines


def comparison_table(agents, case_results):
    header = f"{'Agent':<20}{'Route':<7}{'Est. min':<10}{'Actual min':<12}{'On time':<9}{'Cost Rs':<8}"
    lines = [header, "-" * len(header)]
    for agent in agents:
        outcome = case_results[agent.name]["outcome"]
        lines.append(
            f"{agent.name:<20}{outcome['route']:<7}{outcome['estimated_min']:<10}"
            f"{outcome['actual_min']:<12}{'YES' if outcome['on_time'] else 'LATE':<9}"
            f"{outcome['cost']:<8}"
        )
    return lines


def summary_table(agents, results):
    header = f"{'Agent':<20}{'Routes':<10}{'On time':<9}{'Total min':<11}{'Total cost Rs':<13}"
    lines = [header, "-" * len(header)]
    for agent in agents:
        outcomes = [results[case.name][agent.name]["outcome"] for case in TEST_CASES]
        routes = " ".join(o["route"] for o in outcomes)
        on_time = sum(o["on_time"] for o in outcomes)
        minutes = sum(o["actual_min"] for o in outcomes)
        cost = sum(o["cost"] for o in outcomes)
        lines.append(
            f"{agent.name:<20}{routes:<10}{f'{on_time}/{len(outcomes)}':<9}"
            f"{minutes:<11.1f}{cost:<13}"
        )
    return lines


def learning_demo():
    """Show the learning agent before and after it has experience."""
    untrained, trained = LearningAgent(), LearningAgent()
    trained.train()
    lines = [LINE, "Learning agent: before and after experience", LINE]
    for scenario in TEST_CASES:
        before = evaluate(scenario, untrained.decide(scenario).route)
        after = evaluate(scenario, trained.decide(scenario).route)
        lines.append(
            f"{scenario.name}: before -> Route {before['route']} "
            f"({before['actual_min']} min, Rs {before['cost']}) | "
            f"after -> Route {after['route']} "
            f"({after['actual_min']} min, Rs {after['cost']})"
        )
    return lines


def main():
    agents, results = run_all()
    lines = ["SMART FOOD DELIVERY AGENT - seven agent types, three test cases", ""]

    for scenario in TEST_CASES:
        lines += describe_scenario(scenario)
        for agent in agents:
            decision = results[scenario.name][agent.name]["decision"]
            lines.append("")
            lines.append(f"[{agent.name} Agent]")
            for step in decision.reasoning:
                lines.append(f"  {step}")
            lines.append(f"  ACTIONS: {' -> '.join(decision.actions)}")
        lines.append("")
        lines.append(f"Results for {scenario.name}:")
        lines += comparison_table(agents, results[scenario.name])
        lines.append("")

    lines += learning_demo()
    lines.append("")
    lines += [LINE, "Summary over the three test cases", LINE]
    lines += summary_table(agents, results)

    text = "\n".join(lines)
    print(text)
    with open("results.txt", "w", encoding="utf-8") as file:
        file.write(text + "\n")


if __name__ == "__main__":
    main()
