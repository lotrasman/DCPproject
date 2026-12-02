"""
database.py

Reads my sleep CSV, checks and cleans every value, and saves the rows into
a SQLite database. Also has the SQL queries that the menu and the GUI use.

Run it on its own to load the database and print the SQL reports:
    python database.py
"""

import sqlite3
from datetime import datetime

import pandas as pd

CSV_FILE = "data/my_data.csv"
DB_FILE = "data/sleep.db"

# The columns in my CSV file, in order
COLUMNS = ["date", "bedtime", "wake_time", "sleep_mins", "deep_mins", "rem_mins",
           "workout_mins", "alcohol", "meals", "mood", "energy"]

# Lowest and highest value that makes sense for each number column
LIMITS = {
    "sleep_mins": (0, 900),      # 0 to 15 hours
    "deep_mins": (0, 300),
    "rem_mins": (0, 300),
    "workout_mins": (0, 300),
    "meals": (0, 6),
    "mood": (1, 5),
    "energy": (1, 5),
}
NUMBER_COLUMNS = list(LIMITS.keys())

ALCOHOL_VALUES = ["none", "light", "party"]

# Shown next to each column when the user types in a new row
HINTS = {
    "date": "YYYY-MM-DD",
    "bedtime": "HH:MM, 24 hour",
    "wake_time": "HH:MM, 24 hour",
    "sleep_mins": "minutes asleep",
    "deep_mins": "minutes",
    "rem_mins": "minutes",
    "workout_mins": "minutes, 0 if none",
    "alcohol": "none / light / party",
    "meals": "0-6",
    "mood": "1-5",
    "energy": "1-5",
}


def matches_format(text: str, pattern: str) -> bool:
    """True if text is a date/time in the given pattern, e.g. "%H:%M" for 23:30."""
    try:
        datetime.strptime(text, pattern)
        return True
    except ValueError:
        return False


def check_value(column: str, text: str) -> str:
    """
    Check one value, either from the CSV file or typed into the app.

    Returns a message saying what is wrong, or "" if the value is fine.
    An empty value is fine (I leave a value empty when I didn't record it),
    except for the date, which every row must have.
    """
    if text == "":
        if column == "date":
            return "every row needs a date"
        return ""

    if column == "date":
        if not matches_format(text, "%Y-%m-%d"):
            return f"date '{text}' should look like 2026-11-25"

    elif column == "bedtime" or column == "wake_time":
        if not matches_format(text, "%H:%M"):
            return f"{column} '{text}' should look like 23:30"
        # I never go to bed in the middle of the day, so this is probably
        # a 12 hour clock typo (e.g. 11:55 instead of 23:55)
        hour = int(text.split(":")[0])
        if column == "bedtime" and 10 <= hour < 18:
            return f"bedtime {text} is in the daytime, is it a typo?"

    elif column == "alcohol":
        if text not in ALCOHOL_VALUES:
            return f"alcohol '{text}' should be none, light or party"

    else:
        # Every other column is a whole number with a lowest and highest value
        low, high = LIMITS[column]
        try:
            number = int(text)
        except ValueError:
            return f"{column} '{text}' is not a whole number"
        if number < low or number > high:
            return f"{column} {number} should be between {low} and {high}"

    return ""


def time_to_minutes(text: str) -> int:
    """Turn a time like "23:30" into minutes after midnight (1410)."""
    hours, minutes = text.split(":")
    return int(hours) * 60 + int(minutes)


def minutes_in_bed(bedtime, wake_time):
    """Minutes from going to bed until waking up, or None if a time is missing."""
    if pd.isna(bedtime) or pd.isna(wake_time):
        return None
    bed = time_to_minutes(bedtime)
    wake = time_to_minutes(wake_time)
    # If I went to bed before midnight, waking up is on the next day
    if wake < bed:
        wake = wake + 24 * 60
    return wake - bed


def day_of_week(date_text: str) -> str:
    """Turn a date like "2026-11-24" into the day name ("Tuesday")."""
    return datetime.strptime(date_text, "%Y-%m-%d").strftime("%A")


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Check every value in the CSV. Bad values are printed and made empty,
    rows without a date and repeated dates are removed, and the number
    columns are turned from text into numbers.
    """
    problems = 0
    for index, row in df.iterrows():
        for column in COLUMNS:
            error = check_value(column, row[column])
            if error != "":
                # index starts at 0 and line 1 is the header, so the line in the file is index + 2
                print(f"  Line {index + 2}: {error} -> left empty")
                df.loc[index, column] = ""
                problems += 1

    # Only keep the first row for each date, and drop rows with no date
    repeated = df.duplicated(subset=["date"])
    for date in df.loc[repeated, "date"]:
        print(f"  {date} is in the file more than once -> only the first row is kept")
        problems += 1
    keep = (df["date"] != "") & ~repeated
    df = df[keep].copy()    # .copy() makes it a new table, so pandas lets me change it

    # Empty text becomes a missing value (NULL in the database, NaN in pandas).
    # I don't use 0, because 0 minutes of sleep would pull the averages down.
    for column in COLUMNS:
        df.loc[df[column] == "", column] = None

    # float and not int, because a missing value (NaN) can only be stored in a float
    df[NUMBER_COLUMNS] = df[NUMBER_COLUMNS].astype(float)

    print(f"  {problems} problem(s) found")
    return df


def add_calculated_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Add the columns I don't record myself: day of the week, time in bed and sleep efficiency."""
    df["day"] = df["date"].apply(day_of_week)

    in_bed = []
    for index, row in df.iterrows():
        in_bed.append(minutes_in_bed(row["bedtime"], row["wake_time"]))
    df["in_bed_mins"] = in_bed

    # Efficiency = how much of the time in bed I was actually asleep, in %
    df["efficiency"] = (df["sleep_mins"] / df["in_bed_mins"] * 100).round(1)

    # Being asleep for longer than I was in bed is impossible, so a value in that row is wrong
    impossible = df["efficiency"] > 100
    for date in df.loc[impossible, "date"]:
        print(f"  {date}: asleep longer than in bed, check the times -> efficiency left empty")
    df.loc[impossible, "efficiency"] = None
    return df


def save_to_database(df: pd.DataFrame) -> None:
    """Empty the sleep table and put all the rows from df into it."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""CREATE TABLE IF NOT EXISTS sleep (
        date TEXT PRIMARY KEY,
        day TEXT,
        bedtime TEXT,
        wake_time TEXT,
        in_bed_mins INTEGER,
        sleep_mins INTEGER,
        efficiency REAL,
        deep_mins INTEGER,
        rem_mins INTEGER,
        workout_mins INTEGER,
        alcohol TEXT,
        meals INTEGER,
        mood INTEGER,
        energy INTEGER
    )""")
    # The CSV is the master copy, so the table is filled again from it every time
    cursor.execute("DELETE FROM sleep")
    conn.commit()
    df.to_sql("sleep", conn, if_exists="append", index=False)
    conn.close()


def load_database() -> None:
    """Read the CSV, clean it and save it in the database."""
    print(f"Loading {CSV_FILE}...")
    # dtype=str reads every value as text, so I can check it myself.
    # fillna("") turns empty cells into empty text.
    df = pd.read_csv(CSV_FILE, dtype=str).fillna("")
    df = clean_data(df)
    df = add_calculated_columns(df)
    save_to_database(df)
    print(f"Saved {len(df)} rows into {DB_FILE}")


def run_query(sql: str, params: tuple = ()) -> pd.DataFrame:
    """Run a SELECT on my database and give the answer back as a DataFrame."""
    conn = sqlite3.connect(DB_FILE)
    answer = pd.read_sql_query(sql, conn, params=params)
    conn.close()
    return answer.round(1)


def all_rows() -> pd.DataFrame:
    """Every row in the table, oldest first."""
    return run_query("SELECT * FROM sleep ORDER BY date")


def find_day(date: str) -> pd.DataFrame:
    """The row for one date (empty if there isn't one)."""
    return run_query("SELECT * FROM sleep WHERE date = ?", (date,))


def nights_with_alcohol(level: str) -> pd.DataFrame:
    """Every night with this alcohol level (none / light / party)."""
    return run_query("""SELECT date, day, sleep_mins, deep_mins, rem_mins, efficiency, mood, energy
                        FROM sleep
                        WHERE alcohol = ?
                        ORDER BY date""", (level,))


# Ready made SQL reports. The key is the name the user sees.
REPORTS = {
    "Overall averages": """
        SELECT COUNT(*) AS rows, AVG(sleep_mins) AS avg_sleep, MIN(sleep_mins) AS min_sleep,
               MAX(sleep_mins) AS max_sleep, AVG(deep_mins) AS avg_deep, AVG(rem_mins) AS avg_rem,
               AVG(mood) AS avg_mood, AVG(energy) AS avg_energy
        FROM sleep""",
    "Averages for each alcohol level": """
        SELECT alcohol, COUNT(*) AS nights, AVG(sleep_mins) AS avg_sleep,
               AVG(deep_mins) AS avg_deep, AVG(rem_mins) AS avg_rem, AVG(efficiency) AS avg_efficiency
        FROM sleep
        WHERE alcohol IS NOT NULL
        GROUP BY alcohol
        ORDER BY avg_sleep DESC""",
    "Days I worked out": """
        SELECT date, day, workout_mins, sleep_mins, deep_mins, rem_mins
        FROM sleep
        WHERE workout_mins > 0
        ORDER BY workout_mins DESC""",
    "My 5 longest sleeps": """
        SELECT date, day, bedtime, wake_time, sleep_mins
        FROM sleep
        WHERE sleep_mins IS NOT NULL
        ORDER BY sleep_mins DESC
        LIMIT 5""",
    "Nights under 6 hours": """
        SELECT date, day, bedtime, wake_time, sleep_mins, alcohol
        FROM sleep
        WHERE sleep_mins < 360
        ORDER BY sleep_mins""",
    "Rows with missing values": """
        SELECT date, sleep_mins, deep_mins, rem_mins, workout_mins, meals, mood, energy
        FROM sleep
        WHERE sleep_mins IS NULL OR workout_mins IS NULL OR meals IS NULL
           OR mood IS NULL OR energy IS NULL
        ORDER BY date""",
}


def add_row(values: dict) -> list:
    """
    Check a new row (a dictionary of column -> text) and, if everything is fine,
    add it to the end of the CSV file and reload the database.
    Returns a list of problems. An empty list means the row was saved.
    """
    problems = []
    for column in COLUMNS:
        error = check_value(column, values[column])
        if error != "":
            problems.append(error)

    if len(problems) == 0 and len(find_day(values["date"])) > 0:
        problems.append(f"there is already a row for {values['date']}")

    if len(problems) == 0:
        line = ",".join([values[column] for column in COLUMNS])
        with open(CSV_FILE, "a") as file:
            file.write(line + "\n")
        load_database()

    return problems


if __name__ == "__main__":
    load_database()
    for name, sql in REPORTS.items():
        print()
        print(name)
        print(run_query(sql).to_string(index=False))
