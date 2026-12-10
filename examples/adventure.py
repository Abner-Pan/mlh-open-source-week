#!/usr/bin/env python3
"""A small choose-your-own-adventure game.

Generated with GitHub Copilot during MLH Global Hack Week:
Open Source Week (December 2026) for the "Use GitHub Copilot to
Build a Simple Application" challenge, then verified locally.
"""

import sys


def choose(prompt, choices):
    """Prompt until one of the offered numbered choices is selected."""
    while True:
        print(f"\n{prompt}")
        for number, (label, _value) in enumerate(choices, start=1):
            print(f"  {number}. {label}")
        answer = input("> ").strip()
        if answer.isdigit():
            index = int(answer) - 1
            if 0 <= index < len(choices):
                return choices[index][1]
        print("Please enter one of the listed numbers.")


def main():
    print("=== The Clockwork Tower ===")
    print("You wake in a round room beneath a ticking tower.")
    print("Three doors stand before you: oak, iron, and glass.")

    door = choose(
        "Which door do you open?",
        [
            ("Open the oak door.", "oak"),
            ("Open the iron door.", "iron"),
            ("Open the glass door.", "glass"),
        ],
    )

    if door == "oak":
        print("\nBeyond the oak door is a moonlit garden.")
        action = choose(
            "A silver key glints in the fountain. What do you do?",
            [
                ("Take the silver key.", "key"),
                ("Leave it and follow the path.", "path"),
            ],
        )
        if action == "key":
            print("\nThe key unlocks a gate in the garden wall.")
            print("ENDING: Keeper of the Garden Gate")
        else:
            print("\nThe path loops forever under the same moon.")
            print("ENDING: Lost in the Moon Garden")
        return

    if door == "iron":
        print("\nA spiral stair climbs into darkness.")
        action = choose(
            "A lantern hangs beside a narrow window. What do you do?",
            [
                ("Take the lantern and climb.", "lantern"),
                ("Climb by touch in the dark.", "dark"),
            ],
        )
        if action == "lantern":
            print("\nThe lantern reveals painted stars on every step.")
            final = choose(
                "At the top, a voice asks for a secret. What do you offer?",
                [
                    ("Speak your true name.", "speak"),
                    ("Stay silent.", "silent"),
                ],
            )
            if final == "speak":
                print("\nThe stars vanish. At sunrise, you wake safely at home.")
                print("ENDING: The Dreamer Awakened")
            else:
                print("\nThe library fades, and the door carries you home.")
                print("ENDING: The Quiet Wanderer")
        else:
            print("\nAt the top, you reach the bell just as it begins to ring.")
            choice = choose(
                "Which face of the bell do you strike?",
                [
                    ("Strike the silver side.", "silver"),
                    ("Strike the golden side.", "gold"),
                ],
            )
            if choice == "silver":
                print("\nThe bell opens a path to morning. You return home at dawn.")
                print("ENDING: Bellkeeper of Dawn")
            else:
                print("\nThe golden resonance traps you in an endless echo.")
                print("ENDING: Lost to the Echo")
        return

    print("\nThrough the glass door, you see yesterday's version of yourself.")
    action = choose(
        "Your past self beckons. What do you do?",
        [
            ("Step through and warn yourself.", "warn"),
            ("Wave, then close the door.", "wave"),
        ],
    )
    if action == "warn":
        print("\nTime folds gently, and you wake with a second chance.")
        print("ENDING: The Second Chance")
    else:
        print("\nThe tower clock stops, preserving this moment forever.")
        print("ENDING: The Frozen Hour")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\nAdventure abandoned.")
        sys.exit(130)
