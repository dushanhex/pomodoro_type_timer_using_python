import time
import json
import sys
import os
from datetime import datetime, date, timedelta
from pathlib import Path


WORK_MINUTES    = 25
SHORT_BREAK     = 5
LONG_BREAK      = 15
LONG_BREAK_EVERY = 4   # long break after every N pomodoros
STATS_FILE      = Path.home() / ".pomodoro_stats.json"



def load_data() -> dict:
    if STATS_FILE.exists():
        with open(STATS_FILE) as f:
            return json.load(f)
    return {"sessions": [], "total_pomodoros": 0}


def save_data(data: dict):
    with open(STATS_FILE, "w") as f:
        json.dump(data, f, indent=2)


def format_duration(seconds: int) -> str:
    m, s = divmod(seconds, 60)
    return f"{m:02d}:{s:02d}"


def countdown(label: str, minutes: int, color_code: str = ""):
    total = minutes * 60
    reset = "\033[0m"
    print(f"\n{color_code}{'─'*40}{reset}")
    print(f"{color_code}  {label}  ({minutes} min){reset}")
    print(f"{color_code}{'─'*40}{reset}")

    start_time = time.time()
    try:
        while True:
            elapsed = int(time.time() - start_time)
            remaining = total - elapsed
            if remaining <= 0:
                break
            bar_len = 30
            filled = int(bar_len * elapsed / total)
            bar = "█" * filled + "░" * (bar_len - filled)
            print(f"\r  {color_code}[{bar}] {format_duration(remaining)}{reset}  ", end="", flush=True)
            time.sleep(0.5)
    except KeyboardInterrupt:
        print(f"\n\n  ⚠️  Session interrupted.")
        return False

    print(f"\r  {color_code}[{'█'*30}] 00:00{reset}  ")
    return True


def beep(times: int = 3):
    """Terminal bell as notification."""
    for _ in range(times):
        print("\a", end="", flush=True)
        time.sleep(0.3)


def run_timer():
    data = load_data()
    pomodoro_count = 0

    GREEN  = "\033[92m"
    CYAN   = "\033[96m"
    YELLOW = "\033[93m"
    BOLD   = "\033[1m"
    RESET  = "\033[0m"

    print(f"\n{BOLD}🍅 Pomodoro Timer{RESET}")
    print(f"  Work: {WORK_MINUTES}m  |  Short break: {SHORT_BREAK}m  |  Long break: {LONG_BREAK}m")
    print(f"  Stats saved to: {STATS_FILE}")
    print(f"\n  Press {BOLD}Ctrl+C{RESET} during any session to stop.\n")

    task = input("  📝 What are you working on? (optional): ").strip() or "Focus session"

    while True:
        pomodoro_count += 1
        session_num = data["total_pomodoros"] + pomodoro_count

        print(f"\n  {BOLD}Pomodoro #{session_num}{RESET} — {task}")

        # ── Work session ──
        started_at = datetime.now().isoformat()
        completed = countdown(f"🍅 FOCUS — {task}", WORK_MINUTES, GREEN)

        if not completed:
            print("  Session not saved (interrupted during work).")
            break

        beep(2)
        print(f"\n  ✅  {BOLD}Pomodoro complete!{RESET} Great work.")

        # Save session
        data["sessions"].append({
            "date": started_at[:10],
            "started_at": started_at,
            "task": task,
            "duration_min": WORK_MINUTES,
            "completed": True,
        })
        data["total_pomodoros"] = data.get("total_pomodoros", 0) + 1
        save_data(data)

        # ── Break ──
        if pomodoro_count % LONG_BREAK_EVERY == 0:
            print(f"\n  🌟 {BOLD}Time for a long break!{RESET}")
            take = input(f"  Take a {LONG_BREAK}-min long break? [Y/n]: ").strip().lower()
            if take != "n":
                completed = countdown(f"☕ LONG BREAK", LONG_BREAK, YELLOW)
                beep(1)
        else:
            take = input(f"  Take a {SHORT_BREAK}-min short break? [Y/n]: ").strip().lower()
            if take != "n":
                completed = countdown(f"🌿 SHORT BREAK", SHORT_BREAK, CYAN)
                beep(1)

        again = input("\n  Start another Pomodoro? [Y/n]: ").strip().lower()
        if again == "n":
            break

    total_today = sum(
        1 for s in data["sessions"]
        if s["date"] == date.today().isoformat() and s["completed"]
    )
    print(f"\n  🏁 Session ended. Today's total: {BOLD}{total_today} pomodoro(s){RESET}")
    print(f"  Run  {BOLD}python pomodoro.py stats{RESET}  to see your full stats.\n")


def show_stats():
    data = load_data()
    sessions = data.get("sessions", [])

    BOLD  = "\033[1m"
    CYAN  = "\033[96m"
    GREEN = "\033[92m"
    RESET = "\033[0m"

    if not sessions:
        print("\n  No sessions recorded yet. Run: python pomodoro.py\n")
        return

    today       = date.today()
    week_start  = today - timedelta(days=today.weekday())

    today_count = sum(1 for s in sessions if s["date"] == str(today))
    week_count  = sum(1 for s in sessions if s["date"] >= str(week_start))
    total       = data.get("total_pomodoros", len(sessions))
    total_min   = sum(s.get("duration_min", 25) for s in sessions)
    total_hours = total_min / 60

    # Task breakdown (all time)
    task_counts: dict = {}
    for s in sessions:
        t = s.get("task", "Unknown")
        task_counts[t] = task_counts.get(t, 0) + 1
    top_tasks = sorted(task_counts.items(), key=lambda x: -x[1])[:5]

    # Daily breakdown (last 7 days)
    daily: dict = {}
    for i in range(6, -1, -1):
        d = str(today - timedelta(days=i))
        daily[d] = sum(1 for s in sessions if s["date"] == d)

    print(f"\n{BOLD}{CYAN}{'─'*44}{RESET}")
    print(f"{BOLD}{CYAN}  📊 Pomodoro Stats{RESET}")
    print(f"{BOLD}{CYAN}{'─'*44}{RESET}")
    print(f"  {BOLD}Today:      {GREEN}{today_count} pomodoro(s){RESET}")
    print(f"  {BOLD}This week:  {GREEN}{week_count} pomodoro(s){RESET}")
    print(f"  {BOLD}All time:   {GREEN}{total} pomodoro(s)  ({total_hours:.1f} hrs focused){RESET}")

    print(f"\n  {BOLD}Last 7 Days:{RESET}")
    for d, count in daily.items():
        bar = "🍅" * count if count else "  —"
        label = "Today" if d == str(today) else d
        print(f"    {label:<12} {bar}  ({count})")

    if top_tasks:
        print(f"\n  {BOLD}Top Tasks:{RESET}")
        for task, count in top_tasks:
            print(f"    {count:>3}x  {task}")

    print(f"\n{CYAN}{'─'*44}{RESET}\n")


def show_history():
    data = load_data()
    sessions = data.get("sessions", [])

    if not sessions:
        print("\n  No sessions yet.\n")
        return

    print(f"\n  {'#':<5} {'Date':<12} {'Started':<10} {'Task':<30} {'Min'}")
    print(f"  {'─'*65}")
    for i, s in enumerate(reversed(sessions[-30:]), 1):
        started = s.get("started_at", "")[:16].replace("T", " ")
        task    = s.get("task", "—")[:28]
        mins    = s.get("duration_min", 25)
        print(f"  {i:<5} {s['date']:<12} {started[11:16]:<10} {task:<30} {mins}")
    print()


#  Entry point 
if __name__ == "__main__":
    arg = sys.argv[1].lower() if len(sys.argv) > 1 else ""

    if arg == "stats":
        show_stats()
    elif arg == "history":
        show_history()
    else:
        try:
            run_timer()
        except KeyboardInterrupt:
            print("\n\n  👋 Goodbye!\n")