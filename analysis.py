"""
analysis.py

pandas analysis and matplotlib charts for my sleep data.

Every chart function draws onto an "ax" (one chart area) that it is given.
That way the same function works in the console menu (in a plt.show() window)
and in the tkinter window (on a canvas).
"""

import sqlite3
from datetime import datetime

import pandas as pd
from matplotlib.figure import Figure

from database import DB_FILE, ALCOHOL_VALUES

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
WORKOUT_GROUPS = ["rest day", "under 60 min", "60+ min"]
SCORES = [1, 2, 3, 4, 5]


def workout_group(minutes) -> str:
    """Put a day into a workout group for question 1."""
    if pd.isna(minutes):
        return None
    if minutes == 0:
        return "rest day"
    if minutes < 60:
        return "under 60 min"
    return "60+ min"


def is_day_before(first: str, second: str) -> bool:
    """True if the date first is exactly one day before the date second."""
    gap = datetime.strptime(second, "%Y-%m-%d") - datetime.strptime(first, "%Y-%m-%d")
    return gap.days == 1


def add_previous_night(df: pd.DataFrame) -> pd.DataFrame:
    """
    A row has that day's mood and energy, and the sleep of the night AFTER it.
    For question 3 I need the sleep of the night BEFORE, which is in the row above.
    This adds prev_sleep_mins, prev_deep_mins and prev_rem_mins. They stay empty
    if the row above isn't the day before (a day is missing from my data).
    """
    for column in ["sleep_mins", "deep_mins", "rem_mins"]:
        before = []
        for i in range(len(df)):
            if i > 0 and is_day_before(df["date"][i - 1], df["date"][i]):
                before.append(df[column][i - 1])
            else:
                before.append(None)
        df["prev_" + column] = before
    return df


def load_dataframe() -> pd.DataFrame:
    """Load the sleep table from the database into a DataFrame and add the extra columns I need."""
    conn = sqlite3.connect(DB_FILE)
    df = pd.read_sql_query("SELECT * FROM sleep ORDER BY date", conn)
    conn.close()
    df["sleep_hours"] = df["sleep_mins"] / 60
    df["workout_group"] = df["workout_mins"].apply(workout_group)
    df = add_previous_night(df)
    return df


def in_order(table: pd.DataFrame, order: list) -> pd.DataFrame:
    """
    groupby sorts the groups A-Z (Friday, Monday, Saturday...).
    This puts the rows in my own order instead, skipping any that aren't there.
    """
    labels = []
    for label in order:
        if label in table.index:
            labels.append(label)
    return table.loc[labels]


def group_table(df: pd.DataFrame, group_column: str, value_columns: list, order: list) -> pd.DataFrame:
    """The average of each value column for every group, and how many rows were used."""
    table = df.groupby(group_column)[value_columns].mean().round(1)
    # count() skips missing values, so this is how many rows have a value in the first column
    table["count"] = df.groupby(group_column)[value_columns[0]].count()
    return in_order(table, order)


def summary(df: pd.DataFrame) -> pd.DataFrame:
    """count, mean, min, max etc. of every number column. count = how many values are not missing."""
    columns = ["sleep_mins", "deep_mins", "rem_mins", "in_bed_mins", "efficiency",
               "workout_mins", "meals", "mood", "energy"]
    return df[columns].describe().round(1)


def workout_table(df: pd.DataFrame) -> pd.DataFrame:
    """Q1: average sleep that night after a rest day, a short workout and a long workout."""
    return group_table(df, "workout_group", ["deep_mins", "sleep_mins", "rem_mins"], WORKOUT_GROUPS)


def alcohol_table(df: pd.DataFrame) -> pd.DataFrame:
    """Q2: average sleep that night for each alcohol level."""
    return group_table(df, "alcohol", ["sleep_mins", "deep_mins", "rem_mins", "efficiency"], ALCOHOL_VALUES)


def mood_table(df: pd.DataFrame) -> pd.DataFrame:
    """Q3: for each mood score, how much I had slept the night before."""
    return group_table(df, "mood", ["prev_sleep_mins", "prev_deep_mins", "prev_rem_mins"], SCORES)


def energy_table(df: pd.DataFrame) -> pd.DataFrame:
    """Q3: for each energy score, how much I had slept the night before."""
    return group_table(df, "energy", ["prev_sleep_mins", "prev_deep_mins", "prev_rem_mins"], SCORES)


def day_table(df: pd.DataFrame) -> pd.DataFrame:
    """Average sleep (the night after), mood and energy for each day of the week."""
    return group_table(df, "day", ["sleep_mins", "deep_mins", "mood", "energy"], DAYS)


def chart_sleep_over_time(df: pd.DataFrame, ax) -> None:
    """Line chart of total, deep and REM sleep for every night."""
    ax.plot(df["date"], df["sleep_hours"], marker="o", label="Total sleep")
    ax.plot(df["date"], df["deep_mins"] / 60, marker="o", label="Deep")
    ax.plot(df["date"], df["rem_mins"] / 60, marker="o", label="REM")
    ax.set_title("My sleep every night")
    ax.set_xlabel("Date (the night after this day)")
    ax.set_ylabel("Hours")
    ax.tick_params(axis="x", labelrotation=90)
    ax.grid(alpha=0.3)
    ax.legend()


def chart_sleep_hours(df: pd.DataFrame, ax) -> None:
    """Histogram of how many hours I sleep, with a line at the average."""
    hours = df["sleep_hours"].dropna()
    ax.hist(hours, bins=8, edgecolor="black")
    ax.axvline(hours.mean(), color="red", linestyle="--", label=f"Average: {hours.mean():.1f} hours")
    ax.set_title("How long I usually sleep")
    ax.set_xlabel("Hours asleep")
    ax.set_ylabel("Number of nights")
    ax.legend()


def chart_workout(df: pd.DataFrame, ax) -> None:
    """Q1: scatter of workout minutes vs deep sleep that night."""
    ax.scatter(df["workout_mins"], df["deep_mins"], s=60, alpha=0.7)
    ax.set_title("Q1: Workout that day vs deep sleep that night")
    ax.set_xlabel("Workout (minutes, 0 = rest day)")
    ax.set_ylabel("Deep sleep (minutes)")
    ax.grid(alpha=0.3)


def chart_alcohol(df: pd.DataFrame, ax) -> None:
    """Q2: bar chart of average sleep, deep and REM for each alcohol level."""
    table = alcohol_table(df)
    table[["sleep_mins", "deep_mins", "rem_mins"]].plot.bar(ax=ax)
    ax.set_title("Q2: Average sleep for each alcohol level")
    ax.set_xlabel("Alcohol that day")
    ax.set_ylabel("Average minutes")
    ax.tick_params(axis="x", labelrotation=0)
    ax.legend(["Total sleep", "Deep", "REM"])


def chart_mood(df: pd.DataFrame, ax) -> None:
    """Q3: scatter of the sleep the night before vs mood and energy."""
    hours_before = df["prev_sleep_mins"] / 60
    ax.scatter(hours_before, df["energy"], s=80, alpha=0.6, label="Energy")
    ax.scatter(hours_before, df["mood"], s=80, alpha=0.6, marker="s", label="Mood")
    ax.set_title("Q3: Sleep the night before vs mood and energy")
    ax.set_xlabel("Sleep the night before (hours)")
    ax.set_ylabel("Score (1-5)")
    ax.grid(alpha=0.3)
    ax.legend()


def chart_days(df: pd.DataFrame, ax) -> None:
    """Bar chart of average sleep for each day of the week."""
    table = day_table(df)
    ax.bar(table.index, table["sleep_mins"] / 60)
    ax.set_title("Average sleep for each day of the week")
    ax.set_xlabel("Day (the night after this day)")
    ax.set_ylabel("Average hours asleep")
    ax.tick_params(axis="x", labelrotation=45)


# Every chart with the file name it is saved as
CHARTS = {
    "sleep_over_time": chart_sleep_over_time,
    "sleep_hours": chart_sleep_hours,
    "q1_workout": chart_workout,
    "q2_alcohol": chart_alcohol,
    "q3_mood_energy": chart_mood,
    "day_of_week": chart_days,
}


def save_all_charts(df: pd.DataFrame) -> None:
    """Save every chart as a .png file in the images folder, for my README."""
    for name, chart in CHARTS.items():
        fig = Figure(figsize=(9, 5))
        ax = fig.add_subplot(111)
        chart(df, ax)
        fig.tight_layout()
        fig.savefig(f"images/{name}.png")
        print(f"Saved images/{name}.png")
