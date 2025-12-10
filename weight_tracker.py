import tkinter as tk
from tkinter import messagebox, ttk
import json
import os
from datetime import datetime, timedelta
import matplotlib.pyplot as plt

DATA_FILE = "weights.json"
GOAL_FILE = "goal.json"

# -------------------- Data Handling -------------------- #
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

def add_entry(weight):
    data = load_data()
    today = datetime.now().strftime("%Y-%m-%d")
    data[today] = weight
    save_data(data)

def load_goal():
    if os.path.exists(GOAL_FILE):
        with open(GOAL_FILE, "r") as f:
            return json.load(f).get("goal")
    return None

def save_goal(goal):
    with open(GOAL_FILE, "w") as f:
        json.dump({"goal": goal}, f)

# -------------------- Week Grouping -------------------- #
def get_week_groups():
    data = load_data()
    if not data:
        return []

    entries = sorted(
        ((datetime.strptime(d, "%Y-%m-%d"), w) for d, w in data.items()),
        key=lambda x: x[0]
    )

    first_date = entries[0][0]
    week_start = first_date
    first_week_end = week_start + timedelta(days=(6 - week_start.weekday()))

    weeks = []
    current_week_weights = []
    current_start = week_start
    week_end = first_week_end

    for date, weight in entries:
        if date > week_end:
            weeks.append((current_start, current_week_weights))
            current_start = week_end + timedelta(days=1)
            week_end = current_start + timedelta(days=6)
            current_week_weights = []

        current_week_weights.append(weight)

    weeks.append((current_start, current_week_weights))
    return weeks

def get_all_weekly_averages():
    weeks = get_week_groups()
    return {
        start.strftime("%Y-%m-%d"): (sum(w) / len(w))
        for start, w in weeks
    }

def get_weekly_data():
    weeks = get_week_groups()
    if len(weeks) == 0:
        return [], []
    if len(weeks) == 1:
        return weeks[-1][1], []
    return weeks[-1][1], weeks[-2][1]

def average(values):
    return sum(values) / len(values) if values else 0

# -------------------- GUI Functions -------------------- #
def submit_weight():
    try:
        weight = float(entry_weight.get())
    except ValueError:
        messagebox.showerror("Invalid Input", "Enter a valid number.")
        return

    add_entry(weight)
    entry_weight.delete(0, tk.END)
    update_display()
    messagebox.showinfo("Saved", "Today's weight has been recorded.")

def set_goal():
    try:
        goal = float(goal_entry.get())
    except ValueError:
        messagebox.showerror("Invalid Goal", "Enter a valid goal number.")
        return

    save_goal(goal)
    messagebox.showinfo("Goal Set", f"Goal set to {goal} kg")
    update_display()

def reset_data():
    confirm = messagebox.askyesno(
        "Reset All Data",
        "⚠️ Are you sure you want to permanently delete ALL data?"
    )
    if confirm:
        if os.path.exists(DATA_FILE):
            os.remove(DATA_FILE)
        if os.path.exists(GOAL_FILE):
            os.remove(GOAL_FILE)
        update_display()
        messagebox.showinfo("Reset Complete", "All data has been deleted.")

def update_display():
    data = load_data()
    listbox.delete(0, tk.END)
    for date_str, weight in sorted(data.items(), reverse=True):
        listbox.insert(tk.END, f"{date_str} — {weight:.1f} kg")

    this_week, last_week = get_weekly_data()
    avg_this = average(this_week)
    avg_last = average(last_week)
    diff = avg_this - avg_last

    label_avg_this.config(text=f"This Week Avg: {avg_this:.2f} kg" if this_week else "This Week Avg: N/A")
    label_avg_last.config(text=f"Last Week Avg: {avg_last:.2f} kg" if last_week else "Last Week Avg: N/A")

    if last_week and this_week:
        sign = "↑" if diff > 0 else "↓"
        label_diff.config(text=f"Change: {sign} {abs(diff):.2f} kg")
    else:
        label_diff.config(text="Change: N/A")

    # ----- Goal Status -----
    goal = load_goal()
    if goal and data:
        latest_weight = list(sorted(data.items()))[-1][1]
        remaining = latest_weight - goal

        if remaining > 0:
            goal_label.config(
                text=f"Goal: {goal} kg | {remaining:.2f} kg above"
            )
        elif remaining < 0:
            goal_label.config(
                text=f"Goal: {goal} kg | {abs(remaining):.2f} kg to go"
            )
        else:
            goal_label.config(text="🎉 Goal Reached!")
    else:
        goal_label.config(text="Goal: Not Set")

    # ----- Total Change Since Start -----
    if len(data) >= 2:
        sorted_weights = sorted(data.items())
        start_weight = sorted_weights[0][1]
        current_weight = sorted_weights[-1][1]
        net = current_weight - start_weight

        sign = "↑" if net > 0 else "↓"
        label_since.config(
            text=f"Since Start: {sign} {abs(net):.2f} kg"
        )
    else:
        label_since.config(text="Since Start: N/A")

# -------------------- Graph -------------------- #
def show_graph():
    data = load_data()
    if not data:
        messagebox.showinfo("No data", "No weight entries recorded yet.")
        return

    dates = sorted(data.keys())
    weights = [data[d] for d in dates]
    x = list(range(1, len(weights) + 1))

    plt.figure(figsize=(8, 4))
    plt.plot(x, weights, marker="o")
    plt.xlabel("Entry Number")
    plt.ylabel("Weight (kg)")
    plt.title("Weight Over Time")
    ax = plt.gca()
    ax.set_xticks(x)
    ax.set_xticklabels([str(n) for n in x])
    plt.grid(True)
    plt.tight_layout()
    plt.show()

# -------------------- Weekly Averages Table -------------------- #
def show_weekly_table():
    weeks = get_week_groups()
    if not weeks:
        messagebox.showinfo("No Data", "No weekly averages yet.")
        return

    win = tk.Toplevel(root)
    win.title("Weekly Averages")
    win.geometry("520x320")

    tree = ttk.Treeview(win, columns=("week", "avg", "diff"), show="headings")
    tree.heading("week", text="Week Starting")
    tree.heading("avg", text="Average (kg)")
    tree.heading("diff", text="Change")

    tree.pack(fill="both", expand=True)

    for i, (start_date, weights) in enumerate(weeks):
        avg = sum(weights) / len(weights)
        week_str = start_date.strftime("%Y-%m-%d")

        if i == 0:
            diff_str = "—"
        else:
            prev_avg = sum(weeks[i-1][1]) / len(weeks[i-1][1])
            diff = avg - prev_avg
            sign = "↑" if diff > 0 else "↓"
            diff_str = f"{sign} {abs(diff):.2f}"

        tree.insert("", tk.END, values=(week_str, f"{avg:.2f}", diff_str))

# -------------------- GUI Setup -------------------- #
BG = "#0F172A"        # Dark navy
CARD = "#1E293B"      # Card background
FG = "#E5E7EB"        # Soft white text
ENTRYBG = "#0F172A"
ACCENT = "#22C55E"    # Green
DANGER = "#EF4444"    # Red
SECONDARY = "#38BDF8" # Blue
BOXBG = "#020617"

root = tk.Tk()
root.title("Weight Tracker")
root.geometry("420x620")
root.resizable(False, False)
root.configure(bg=BG)

# ---------------- Main Card ----------------
card = tk.Frame(root, bg=CARD, padx=20, pady=20)
card.pack(padx=16, pady=16, fill="both", expand=True)

# ---------------- Title ----------------
tk.Label(
    card, text="WEIGHT TRACKER",
    font=("Segoe UI", 18, "bold"),
    bg=CARD, fg=ACCENT
).pack(pady=(0, 12))

# ---------------- Input Section ----------------
tk.Label(card, text="Enter today's weight (kg)",
         font=("Segoe UI", 11),
         bg=CARD, fg=FG).pack(anchor="w")

entry_weight = tk.Entry(
    card, font=("Segoe UI", 12),
    bg=ENTRYBG, fg=FG,
    insertbackground=FG,
    relief="flat"
)
entry_weight.pack(fill="x", pady=(5, 10))

tk.Button(card, text="Save Entry", command=submit_weight,
          font=("Segoe UI", 11, "bold"),
          bg=ACCENT, fg="#000000",
          relief="flat", height=1).pack(fill="x", pady=5)

# ---------------- Secondary Buttons ----------------
btn_frame = tk.Frame(card, bg=CARD)
btn_frame.pack(fill="x", pady=8)

tk.Button(btn_frame, text="Graph", command=show_graph,
          font=("Segoe UI", 10),
          bg=SECONDARY, fg="#000000",
          relief="flat").pack(side="left", expand=True, fill="x", padx=5)

tk.Button(btn_frame, text="Weekly Table", command=show_weekly_table,
          font=("Segoe UI", 10),
          bg=SECONDARY, fg="#000000",
          relief="flat").pack(side="left", expand=True, fill="x", padx=5)

# ---------------- Reset Button ----------------
tk.Button(card, text="Reset All Data", command=reset_data,
          font=("Segoe UI", 10, "bold"),
          bg=DANGER, fg="white",
          relief="flat").pack(fill="x", pady=(10, 12))

# ---------------- Goal Section ----------------
tk.Label(card, text="Set Goal Weight (kg):",
         font=("Segoe UI", 11),
         bg=CARD, fg=FG).pack(anchor="w")

goal_entry = tk.Entry(
    card, font=("Segoe UI", 12),
    bg=ENTRYBG, fg=FG,
    insertbackground=FG,
    relief="flat"
)
goal_entry.pack(fill="x", pady=(5, 8))

tk.Button(card, text="Set Goal", command=set_goal,
          font=("Segoe UI", 11, "bold"),
          bg=ACCENT, fg="#000000",
          relief="flat").pack(fill="x", pady=4)

goal_label = tk.Label(card, text="Goal: Not Set",
                      font=("Segoe UI", 11, "bold"),
                      bg=CARD, fg=FG)
goal_label.pack(pady=(8, 14))

# ---------------- Entries Box ----------------
tk.Label(card, text="Past Entries",
         font=("Segoe UI", 12, "bold"),
         bg=CARD, fg=FG).pack(anchor="w")

listbox = tk.Listbox(
    card, height=8,
    font=("Consolas", 11),
    bg=BOXBG, fg=FG,
    selectbackground="#334155",
    relief="flat"
)
listbox.pack(fill="both", expand=True, pady=6)

# ---------------- Stats Section ----------------
stats_frame = tk.Frame(card, bg=CARD)
stats_frame.pack(pady=10)

label_avg_this = tk.Label(stats_frame, text="This Week Avg: N/A",
                          font=("Segoe UI", 10),
                          bg=CARD, fg=FG)
label_avg_this.pack()

label_avg_last = tk.Label(stats_frame, text="Last Week Avg: N/A",
                          font=("Segoe UI", 10),
                          bg=CARD, fg=FG)
label_avg_last.pack()

label_diff = tk.Label(stats_frame, text="Change: N/A",
                      font=("Segoe UI", 11, "bold"),
                      bg=CARD, fg=FG)
label_diff.pack(pady=4)

label_since = tk.Label(stats_frame, text="Since Start: N/A",
                       font=("Segoe UI", 11, "bold"),
                       bg=CARD, fg=FG)
label_since.pack()

update_display()
root.mainloop()