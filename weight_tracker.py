import tkinter as tk
from tkinter import messagebox, ttk
import json
import os
from datetime import datetime, timedelta

import matplotlib.pyplot as plt

DATA_FILE = "weights.json"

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


# ----------------------------------------------------------
#   WEEK GROUPING (your required rule)
# ----------------------------------------------------------
def get_week_groups():
    """
    Returns list of (week_start_date, [weights]) following rules:
    - First week begins on the FIRST RECORDED DATE (even if not Monday)
    - First partial week ends on the next Sunday
    - All following weeks are Monday–Sunday
    """
    data = load_data()
    if not data:
        return []

    # Sort entries by date
    entries = sorted(
        ((datetime.strptime(d, "%Y-%m-%d"), w) for d, w in data.items()),
        key=lambda x: x[0]
    )

    first_date = entries[0][0]

    # First week is partial and ends on Sunday
    week_start = first_date
    first_week_end = week_start + timedelta(days=(6 - week_start.weekday()))

    weeks = []
    current_week_weights = []
    current_start = week_start
    week_end = first_week_end

    for date, weight in entries:
        if date > week_end:
            # Save the finished week
            weeks.append((current_start, current_week_weights))

            # Start new full week (Mon–Sun)
            current_start = week_end + timedelta(days=1)
            week_end = current_start + timedelta(days=6)
            current_week_weights = []

        current_week_weights.append(weight)

    # Push last week
    weeks.append((current_start, current_week_weights))
    return weeks


# ----------------------------------------------------------
#   Weekly averages using unified rule
# ----------------------------------------------------------
def get_all_weekly_averages():
    weeks = get_week_groups()
    return {
        start.strftime("%Y-%m-%d"): (sum(w) / len(w))
        for start, w in weeks
    }


# Used for main window "this week / last week"
def get_weekly_data():
    weeks = get_week_groups()

    if len(weeks) == 0:
        return [], []
    if len(weeks) == 1:
        return weeks[-1][1], []

    # Last two completed weeks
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
        sign = "↑" if diff > 0 else "↓" if diff < 0 else "→"
        label_diff.config(text=f"Change: {sign} {abs(diff):.2f} kg")
    else:
        label_diff.config(text="Change: N/A")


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

    plt.xlabel("Entry Number (Day Count)")
    plt.ylabel("Weight (kg)")
    plt.title("Weight Over Time")

    # Force all labels to appear
    ax = plt.gca()
    ax.set_xticks(x)
    ax.set_xticklabels([str(n) for n in x], rotation=45)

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

    tree.column("week", width=140)
    tree.column("avg", width=120)
    tree.column("diff", width=120)

    tree.pack(fill="both", expand=True)

    # Build rows
    for i, (start_date, weights) in enumerate(weeks):
        avg = sum(weights) / len(weights)
        week_str = start_date.strftime("%Y-%m-%d")

        if i == 0:
            diff_str = "—"
        else:
            prev_avg = sum(weeks[i-1][1]) / len(weeks[i-1][1])
            diff = avg - prev_avg
            sign = "↑" if diff > 0 else "↓" if diff < 0 else "→"
            diff_str = f"{sign} {abs(diff):.2f}"

        tree.insert("", tk.END, values=(week_str, f"{avg:.2f}", diff_str))


# -------------------- GUI Setup -------------------- #

BG      = "#121212"
FG      = "#FFFFFF"
ENTRYBG = "#1E1E1E"
BTNBG   = "#1DB954"
BTNFG   = "#000000"
BOXBG   = "#1A1A1A"

root = tk.Tk()
root.title("Weight Tracker")
root.geometry("380x550")
root.resizable(False, False)
root.configure(bg=BG)

frame = tk.Frame(root, padx=10, pady=10, bg=BG)
frame.pack(fill="both", expand=True)

tk.Label(frame, text="Enter today's weight (kg):",
         font=("Arial", 12), bg=BG, fg=FG).pack(pady=5)

entry_weight = tk.Entry(frame, font=("Arial", 12),
                         bg=ENTRYBG, fg=FG,
                         insertbackground=FG)
entry_weight.pack(pady=5)

tk.Button(frame, text="Save Entry", command=submit_weight,
          font=("Arial", 12),
          bg=BTNBG, fg=BTNFG,
          activebackground="#17a74a").pack(pady=5)

tk.Button(frame, text="Show Weight Graph", command=show_graph,
          font=("Arial", 12),
          bg=BTNBG, fg=BTNFG).pack(pady=5)

tk.Button(frame, text="Show Weekly Averages Table",
          command=show_weekly_table,
          font=("Arial", 12),
          bg=BTNBG, fg=BTNFG).pack(pady=5)

tk.Label(frame, text="Past Entries:",
         font=("Arial", 12, "bold"),
         bg=BG, fg=FG).pack(pady=(10, 0))

listbox = tk.Listbox(frame, width=40, height=10,
                     font=("Consolas", 11),
                     bg=BOXBG, fg=FG,
                     selectbackground="#333333")
listbox.pack(pady=5)

label_avg_this = tk.Label(frame, text="This Week Avg: N/A",
                          font=("Arial", 11), bg=BG, fg=FG)
label_avg_this.pack(pady=2)

label_avg_last = tk.Label(frame, text="Last Week Avg: N/A",
                          font=("Arial", 11), bg=BG, fg=FG)
label_avg_last.pack(pady=2)

label_diff = tk.Label(frame, text="Change: N/A",
                      font=("Arial", 11, "bold"),
                      bg=BG, fg=FG)
label_diff.pack(pady=(5, 15))

update_display()
root.mainloop()