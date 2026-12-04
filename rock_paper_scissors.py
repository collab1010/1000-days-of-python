import random
import time


VALID_MOVES = {
    "r": "rock",
    "rock": "rock",
    "p": "paper",
    "paper": "paper",
    "s": "scissors",
    "scissors": "scissors",
}


WIN_RULES = {
    "rock": "scissors",
    "paper": "rock",
    "scissors": "paper",
}

ICONS = {
    "rock": "🪨 Rock",
    "paper": "📄 Paper",
    "scissors": "✂️ Scissors",
}


def get_game_mode() -> int | None:
    """Prompts the user to select a match length. Returns target wins or None for endless."""
    print("\nSelect Game Mode:")
    print("  [1] Best of 3 (First to 2 wins)")
    print("  [2] Best of 5 (First to 3 wins)")
    print("  [3] Endless Mode")

    while True:
        choice = input("\nEnter mode (1, 2, or 3): ").strip()
        if choice == "1":
            return 2
        elif choice == "2":
            return 3
        elif choice == "3":
            return None
        print("❌ Invalid selection. Please enter 1, 2, or 3.")


def get_player_move() -> str:
    """Prompts the user for a move and validates it."""
    while True:
        raw_input = input("\nChoose [R]ock, [P]aper, [S]cissors (or [Q]uit): ").strip().lower()
        if raw_input in ("q", "quit"):
            return "quit"
        if raw_input in VALID_MOVES:
            return VALID_MOVES[raw_input]
        print("❌ Invalid choice. Try typing 'rock', 'paper', 'scissors', or 'r', 'p', 's'.")


def determine_winner(player: str, computer: str) -> str:
    """Compares moves and returns 'player', 'computer', or 'tie'."""
    if player == computer:
        return "tie"
    if WIN_RULES[player] == computer:
        return "player"
    return "computer"


def play_game():
    print("=" * 45)
    print("🎮  WELCOME TO ROCK, PAPER, SCISSORS!  🎮")
    print("=" * 45)

    target_wins = get_game_mode()
    scores = {"player": 0, "computer": 0, "ties": 0}
    streak = 0
    round_num = 1

    while True:
        print(f"\n--- Round {round_num} ---")
        player_move = get_player_move()

        if player_move == "quit":
            print("\n👋 Thanks for playing! Exiting match...")
            break

        computer_move = random.choice(list(WIN_RULES.keys()))

        print("Rock...", end=" ", flush=True)
        time.sleep(0.3)
        print("Paper...", end=" ", flush=True)
        time.sleep(0.3)
        print("Scissors... SHOOT!\n")
        time.sleep(0.2)

        print(f"You chose:      {ICONS[player_move]}")
        print(f"Computer chose: {ICONS[computer_move]}\n")

        result = determine_winner(player_move, computer_move)

        if result == "player":
            scores["player"] += 1
            streak += 1
            print(f"🎉 You win this round! (Current win streak: {streak})")
        elif result == "computer":
            scores["computer"] += 1
            streak = 0
            print("🤖 Computer wins this round!")
        else:
            scores["ties"] += 1
            print("🤝 It's a tie!")


        print(f"\n📊 SCOREBOARD -> You: {scores['player']} | Computer: {scores['computer']} | Ties: {scores['ties']}")

        if target_wins:
            if scores["player"] == target_wins:
                print("\n🏆 CONGRATULATIONS! You won the match! 🏆")
                break
            elif scores["computer"] == target_wins:
                print("\n💀 GAME OVER! The computer won the match.")
                break

        round_num += 1

    # Final Summary
    print("\n" + "=" * 45)
    print("🏁 FINAL MATCH SUMMARY")
    print(f"Total Rounds Played: {round_num}")
    print(f"Final Score -> You: {scores['player']} | Computer: {scores['computer']} | Ties: {scores['ties']}")
    print("=" * 45)


if __name__ == "__main__":
    play_game()
