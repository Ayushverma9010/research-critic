"""Feature: Beginner Blind Spot Detector — uses Scientific Analyst only."""

from agents.scientific_analyst import analyze


def detect_blind_spots(user_input: str) -> str:
    output = analyze(user_input)
    return (
        "**You are assuming something that experts usually question:**\n\n"
        + output
    )
