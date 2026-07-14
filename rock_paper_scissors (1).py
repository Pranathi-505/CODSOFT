"""
Rock-Paper-Scissors Game
-------------------------
A command-line game where the user plays against the computer.

Features:
- User input (rock / paper / scissors, or r/p/s shortcuts)
- Random computer choice
- Win / lose / tie game logic
- Live scoreboard (wins, losses, draws)
- Achievement badges
- Export game history to CSV and/or PDF
"""

import csv
import random
from datetime import datetime

CHOICES = ["rock", "paper", "scissors"]

WIN_RULES = {
    "rock": "scissors",     # rock beats scissors
    "scissors": "paper",    # scissors beat paper
    "paper": "rock",        # paper beats rock
}

EMOJI = {
    "rock": "🪨",
    "paper": "📄",
    "scissors": "✂️",
}

SHORTCUTS = {"r": "rock", "p": "paper", "s": "scissors"}


# ---------------------------------------------------------------------------
# Core game logic
# ---------------------------------------------------------------------------

def get_user_choice():
    """Prompt the user until they enter a valid choice."""
    while True:
        choice = input("Choose (r)ock, (p)aper, or (s)cissors [or 'q' to quit]: ").strip().lower()

        if choice in ("q", "quit"):
            return None
        if choice in SHORTCUTS:
            return SHORTCUTS[choice]
        if choice in CHOICES:
            return choice

        print("❌ Invalid input. Please enter rock, paper, scissors (or r/p/s).\n")


def get_computer_choice():
    """Randomly select rock, paper, or scissors for the computer."""
    return random.choice(CHOICES)


def determine_winner(user, computer):
    """Return 'user', 'computer', or 'tie' based on game rules."""
    if user == computer:
        return "tie"
    if WIN_RULES[user] == computer:
        return "user"
    return "computer"


# ---------------------------------------------------------------------------
# Scoreboard
# ---------------------------------------------------------------------------

class Scoreboard:
    def __init__(self):
        self.wins = 0
        self.losses = 0
        self.draws = 0
        self.current_win_streak = 0
        self.current_loss_streak = 0
        self.best_win_streak = 0

    def record(self, result):
        if result == "user":
            self.wins += 1
            self.current_win_streak += 1
            self.current_loss_streak = 0
            self.best_win_streak = max(self.best_win_streak, self.current_win_streak)
        elif result == "computer":
            self.losses += 1
            self.current_loss_streak += 1
            self.current_win_streak = 0
        else:
            self.draws += 1
            self.current_win_streak = 0
            self.current_loss_streak = 0

    @property
    def rounds_played(self):
        return self.wins + self.losses + self.draws

    def display(self):
        print("\n┌───────────────── SCOREBOARD ─────────────────┐")
        print(f"│  🏆 Wins: {self.wins:<6} 💻 Losses: {self.losses:<6} 🤝 Draws: {self.draws:<5}│")
        print("└────────────────────────────────────────────────┘")


# ---------------------------------------------------------------------------
# Achievement badges
# ---------------------------------------------------------------------------

def check_new_badges(score, history, earned_badges):
    """Return a list of newly-earned badge names based on current game state."""
    newly_earned = []

    def award(name):
        if name not in earned_badges:
            earned_badges.add(name)
            newly_earned.append(name)

    # First win of the game
    if score.wins == 1 and "First Blood 🩸" not in earned_badges:
        award("First Blood 🩸")

    # Win streaks
    if score.current_win_streak == 3:
        award("Hat Trick 🎩 (3-win streak)")
    if score.current_win_streak == 5:
        award("Unstoppable 🔥 (5-win streak)")
    if score.current_win_streak == 10:
        award("Legendary 👑 (10-win streak)")

    # Comeback: win right after losing 3+ in a row
    if len(history) >= 4:
        last_four = history[-4:]
        prior_three_results = [h["result"] for h in last_four[:3]]
        latest_result = last_four[-1]["result"]
        if prior_three_results == ["computer", "computer", "computer"] and latest_result == "user":
            award("Comeback Kid 💪")

    # Marathon: played 10+ rounds
    if score.rounds_played == 10:
        award("Marathon Player 🏃 (10 rounds)")
    if score.rounds_played == 25:
        award("Iron Will 🛡️ (25 rounds)")

    # Tie streak: 3 draws in a row
    if len(history) >= 3:
        last_three_results = [h["result"] for h in history[-3:]]
        if last_three_results == ["tie", "tie", "tie"]:
            award("Mirror Match 🪞 (3 ties in a row)")

    # Flawless run: at least 5 rounds played, zero losses
    if score.rounds_played == 5 and score.losses == 0 and score.wins >= 4:
        award("Flawless Start ✨ (won first 5, no losses)")

    return newly_earned


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------

def export_to_csv(history, score, earned_badges, filepath):
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Round", "Time", "Your Choice", "Computer Choice", "Result"])
        for entry in history:
            result_label = {"user": "Win", "computer": "Loss", "tie": "Draw"}[entry["result"]]
            writer.writerow([
                entry["round"],
                entry["time"],
                entry["user_choice"].capitalize(),
                entry["computer_choice"].capitalize(),
                result_label,
            ])

        writer.writerow([])
        writer.writerow(["Summary"])
        writer.writerow(["Wins", score.wins])
        writer.writerow(["Losses", score.losses])
        writer.writerow(["Draws", score.draws])
        writer.writerow(["Best Win Streak", score.best_win_streak])

        writer.writerow([])
        writer.writerow(["Badges Earned"])
        if earned_badges:
            for badge in sorted(earned_badges):
                writer.writerow([badge])
        else:
            writer.writerow(["None"])

    print(f"✅ CSV exported to: {filepath}")


def export_to_pdf(history, score, earned_badges, filepath):
    from reportlab.lib.pagesizes import letter
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    )

    doc = SimpleDocTemplate(filepath, pagesize=letter, topMargin=50, bottomMargin=50)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleStyle", parent=styles["Title"], fontSize=20, spaceAfter=6
    )
    subtitle_style = ParagraphStyle(
        "SubtitleStyle", parent=styles["Normal"], fontSize=10,
        textColor=colors.grey, spaceAfter=16
    )
    heading_style = styles["Heading2"]
    normal_style = styles["Normal"]

    story = []

    # Title
    story.append(Paragraph("Rock - Paper - Scissors: Game Report", title_style))
    story.append(Paragraph(
        f"Generated on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}",
        subtitle_style
    ))

    # Summary
    story.append(Paragraph("Final Scoreboard", heading_style))
    summary_data = [
        ["Wins", "Losses", "Draws", "Rounds Played", "Best Win Streak"],
        [score.wins, score.losses, score.draws, score.rounds_played, score.best_win_streak],
    ]
    summary_table = Table(summary_data, hAlign="LEFT")
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2E3B4E")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke]),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 18))

    # Badges
    story.append(Paragraph("Achievement Badges", heading_style))
    if earned_badges:
        for badge in sorted(earned_badges):
            story.append(Paragraph(f"&#8226; {badge}", normal_style))
    else:
        story.append(Paragraph("No badges earned this game.", normal_style))
    story.append(Spacer(1, 18))

    # Round-by-round history
    story.append(Paragraph("Round-by-Round History", heading_style))
    result_label = {"user": "Win", "computer": "Loss", "tie": "Draw"}
    table_data = [["Round", "Time", "Your Choice", "Computer Choice", "Result"]]
    for entry in history:
        table_data.append([
            entry["round"],
            entry["time"],
            entry["user_choice"].capitalize(),
            entry["computer_choice"].capitalize(),
            result_label[entry["result"]],
        ])

    history_table = Table(table_data, hAlign="LEFT", repeatRows=1)
    history_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2E3B4E")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(history_table)

    doc.build(story)
    print(f"✅ PDF exported to: {filepath}")


def handle_export(history, score, earned_badges):
    """Ask the user whether/how they'd like to export their game results."""
    if not history:
        print("No rounds played yet, nothing to export.")
        return

    print("\nExport your game results?")
    print("  1. CSV")
    print("  2. PDF")
    print("  3. Both")
    print("  4. No, skip export")
    choice = input("Choose an option (1-4): ").strip()

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if choice == "1":
        export_to_csv(history, score, earned_badges, f"rps_results_{timestamp}.csv")
    elif choice == "2":
        export_to_pdf(history, score, earned_badges, f"rps_results_{timestamp}.pdf")
    elif choice == "3":
        export_to_csv(history, score, earned_badges, f"rps_results_{timestamp}.csv")
        export_to_pdf(history, score, earned_badges, f"rps_results_{timestamp}.pdf")
    else:
        print("Skipping export.")


# ---------------------------------------------------------------------------
# UI helpers
# ---------------------------------------------------------------------------

def print_banner():
    print("=" * 50)
    print("       🎮  ROCK - PAPER - SCISSORS  🎮")
    print("=" * 50)
    print("Rules: Rock beats Scissors | Scissors beat Paper | Paper beats Rock")
    print("Enter 'q' at any time to quit.\n")


def play_again():
    while True:
        answer = input("\nPlay another round? (y/n): ").strip().lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("Please enter 'y' or 'n'.")


# ---------------------------------------------------------------------------
# Main game loop
# ---------------------------------------------------------------------------

def main():
    print_banner()

    score = Scoreboard()
    history = []
    earned_badges = set()
    round_number = 1

    while True:
        print(f"--- Round {round_number} ---")
        user_choice = get_user_choice()

        if user_choice is None:
            break

        computer_choice = get_computer_choice()
        result = determine_winner(user_choice, computer_choice)

        print(f"\nYou chose:      {user_choice.capitalize()} {EMOJI[user_choice]}")
        print(f"Computer chose: {computer_choice.capitalize()} {EMOJI[computer_choice]}")

        if result == "tie":
            print("🤝 It's a tie!")
        elif result == "user":
            print("🎉 You win this round!")
        else:
            print("💻 Computer wins this round!")

        score.record(result)
        history.append({
            "round": round_number,
            "time": datetime.now().strftime("%H:%M:%S"),
            "user_choice": user_choice,
            "computer_choice": computer_choice,
            "result": result,
        })

        score.display()

        new_badges = check_new_badges(score, history, earned_badges)
        for badge in new_badges:
            print(f"🏅 Achievement unlocked: {badge}")

        if not play_again():
            break

        round_number += 1
        print()

    # ---- Game over: final summary ----
    print("\n" + "=" * 50)
    print("                 GAME OVER")
    print("=" * 50)
    score.display()
    print(f"Best win streak this game: {score.current_win_streak if score.current_win_streak == score.best_win_streak else score.best_win_streak}")

    if score.wins > score.losses:
        print("\n🏆 Congratulations, you won overall! 🏆")
    elif score.losses > score.wins:
        print("\n💻 Computer wins overall. Better luck next time!")
    elif score.rounds_played > 0:
        print("\n🤝 Overall, it's a tie!")

    if earned_badges:
        print("\n🏅 Badges earned this game:")
        for badge in sorted(earned_badges):
            print(f"   • {badge}")
    else:
        print("\nNo badges earned this game. Keep playing to unlock some!")

    handle_export(history, score, earned_badges)

    print("\nThanks for playing! 👋")


if __name__ == "__main__":
    main()
