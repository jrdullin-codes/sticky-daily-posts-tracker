"""Sticky Daily Post Tracker: resets to 0 at 12 AM and keeps a year, month and week history."""
import calendar
import json
import math
import tkinter as tk
from datetime import date
from pathlib import Path

try:  # sharp text on Windows
    from ctypes import windll
    windll.shcore.SetProcessDpiAwareness(1)
except (ImportError, AttributeError, OSError):
    pass

FILE = Path(__file__).with_name("posts.json")
BG, CARD, TEXT, GREY = "#151618", "#1f2023", "#ffffff", "#8b8d91"
LIGHT, DARK = (125, 205, 242), (47, 125, 224)  # the two blues of the ring
FONT = "Segoe UI"


def load():
    if FILE.exists():
        return json.loads(FILE.read_text(encoding="utf-8"))
    return {"start": str(date.today()), "counts": {}}


def save():
    temp = FILE.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    temp.replace(FILE)


def px(number):
    return int(number * scale)


def day_number(day):
    return (day - date.fromisoformat(data["start"])).days + 1


def first_day_of_year(day):  # January 1, or the day you started if that is later
    return max(date.fromisoformat(data["start"]), date(day.year, 1, 1))


def week_of(day):  # days 22 to the end of the month count as Week 4
    return min((day.day - 1) // 7 + 1, 4)


def text(x, y, words, size=10, color=TEXT, anchor="center", command=None, bold=False):
    item = canvas.create_text(px(x), px(y), text=words, anchor=anchor, fill=color,
                              font=(FONT, size, "bold" if bold else "normal"))
    if command:
        canvas.tag_bind(item, "<Button-1>", lambda e: command())


def ring(x, y, radius):
    for angle in range(0, 360, 3):
        mix = (math.cos(math.radians(angle - 45)) + 1) / 2
        color = "#%02x%02x%02x" % tuple(int(d + (l - d) * mix) for l, d in zip(LIGHT, DARK))
        canvas.create_arc(px(x - radius), px(y - radius), px(x + radius), px(y + radius),
                          start=angle, extent=4, style="arc", outline=color, width=px(20))


def round_button(x, y, sign, amount):
    tag = f"button{amount}"
    canvas.create_oval(px(x - 24), px(y - 24), px(x + 24), px(y + 24), fill=CARD, outline="", tags=tag)
    canvas.create_text(px(x), px(y - 2), text=sign, fill=TEXT, font=(FONT, 20), tags=tag)
    canvas.tag_bind(tag, "<Button-1>", lambda e: change(amount))


def header(y, key, words, size, width, fill):
    # key is a year, or (year, month)
    tag = f"head{key[0]}_{key[1]}" if isinstance(key, tuple) else f"head{key}"
    canvas.create_rectangle(px(10), px(y - 15), px(width - 10), px(y + 15),
                            fill=fill, outline="", tags=tag)
    canvas.create_text(px(20), px(y), text=("▼  " if key in opened else "▶  ") + words,
                       anchor="w", fill=TEXT, font=(FONT, size, "bold"), tags=tag)
    canvas.tag_bind(tag, "<Button-1>", lambda e: toggle_block(key))


def history_view(width):
    today = date.today()
    start = date.fromisoformat(data["start"])
    counts = {date.fromisoformat(k): v for k, v in data["counts"].items()}
    cell = (width - 32) / 4
    y = 56

    for year in range(today.year, start.year - 1, -1):  # newest year first
        year_total = sum(v for d, v in counts.items() if d.year == year)
        header(y, year, f"{year} (Total Posts: {year_total})", 13, width, BG)
        y += 36
        if year not in opened:
            continue

        for month in range(1, 13):
            month_days = [(d, v) for d, v in counts.items() if (d.year, d.month) == (year, month)]
            month_total = sum(v for d, v in month_days)
            header(y, (year, month), f"{calendar.month_name[month]} (Total Posts: {month_total})",
                   10, width, CARD)
            y += 30
            if (year, month) not in opened:
                y += 6
                continue

            for week in range(1, 5):
                total = sum(v for d, v in month_days if week_of(d) == week)
                x = 16 + cell * (week - 1)
                key = (year, month, week)
                tag = f"week{year}-{month}-{week}"
                canvas.create_rectangle(px(x + 2), px(y - 10), px(x + cell - 2), px(y + 14),
                                        fill="#2f7de0" if picked == key else CARD, outline="", tags=tag)
                canvas.create_text(px(x + cell / 2), px(y + 2), text=f"Week {week}: {total}",
                                   fill=TEXT, font=(FONT, 8), tags=tag)
                canvas.tag_bind(tag, "<Button-1>", lambda e, k=key: pick_week(k))
            y += 36

            if picked and picked[:2] == (year, month):  # days of the tapped week
                last = calendar.monthrange(year, month)[1]
                days = [date(year, month, n) for n in range(1, last + 1)]
                days = [d for d in days if week_of(d) == picked[2] and start <= d <= today]
                for d in days:
                    text(22, y, f"{d:%b %d, %Y}", 9, GREY, "w")
                    text(width - 22, y, f"Day {day_number(d)} = {counts.get(d, 0)}", 10, anchor="e")
                    y += 24
                if not days:
                    text(width / 2, y, "No tracked days in this week", 9, GREY)
                    y += 24
                y += 10

    # general area: restarts at Day 1 every January 1
    y += 12
    first = first_day_of_year(today)
    text(width / 2, y, str(today.year), 14, bold=True)
    y += 34
    for n in range((today - first).days + 1):
        day = date.fromordinal(first.toordinal() + n)
        canvas.create_rectangle(px(10), px(y - 16), px(width - 10), px(y + 16), fill=CARD, outline="")
        text(22, y, f"Day {n + 1} = {counts.get(day, 0)}", 11, anchor="w", bold=True)
        text(width - 22, y, f"{day:%b %d, %Y}", 9, GREY, "e")
        y += 38

    text(width / 2, y + 4, f"Overall Total Posts: {sum(counts.values())}", 12, bold=True)


def draw(event=None):
    canvas.delete("all")
    width = canvas.winfo_width() / scale
    middle = width / 2
    today = date.today()

    text(14, 20, "Back" if history else "History", command=toggle_history, anchor="w")
    text(width - 14, 20, ("☑" if on_top else "☐") + " Pin on top", command=toggle_top, anchor="e")

    if history:
        history_view(width)
    else:
        ring(middle, 150, 75)
        text(middle, 145, str(data["counts"].get(str(today), 0)), 36, bold=True)
        text(middle, 180, "Posts Today", 9, GREY)
        round_button(middle - 125, 150, "−", -1)
        round_button(middle + 125, 150, "+", 1)
        number = (today - first_day_of_year(today)).days + 1
        text(middle, 258, f"Day {number}", 13, bold=True)

    bottom = canvas.bbox("all")[3] + px(12)
    canvas.config(scrollregion=(0, 0, canvas.winfo_width(), max(bottom, canvas.winfo_height())))


def toggle_block(key):
    opened.symmetric_difference_update({key})  # open if hidden, hide if open
    draw()


def pick_week(key):
    global picked
    picked = None if picked == key else key
    draw()


def change(amount):
    key = str(date.today())
    data["counts"][key] = max(0, data["counts"].get(key, 0) + amount)
    save()
    draw()


def toggle_history():
    global history, picked
    history = not history
    opened.clear()  # History always opens with everything collapsed
    picked = None
    canvas.yview_moveto(0)
    draw()


def toggle_top():
    global on_top
    on_top = not on_top
    window.attributes("-topmost", on_top)
    draw()


def check_midnight():
    global shown_day
    if date.today() != shown_day:  # a new day started: count shows 0 again
        shown_day = date.today()
        draw()
    window.after(1000, check_midnight)


window = tk.Tk()
window.title("Daily Post Tracker")
scale = window.winfo_fpixels("1i") / 96
window.geometry(f"{px(350)}x{px(290)}")
window.minsize(px(320), px(290))
data = load()
save()
history, on_top, shown_day, picked = False, False, date.today(), None
opened = set()  # years and months that are expanded in History
canvas = tk.Canvas(window, bg=BG, highlightthickness=0)
canvas.pack(fill="both", expand=True)
canvas.bind("<Configure>", draw)
canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(-e.delta // 120, "units"))
check_midnight()
window.mainloop()