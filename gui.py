"""
gui.py

tkinter window for exploring my sleep data. It uses the same database.py and
analysis.py as menu.py, only the way you click around is different.
Run it from the project folder (the one with the data folder in it):
    python gui.py
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

import pandas as pd
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

import analysis
import database


def cell(value) -> str:
    """How one value looks in the table: empty instead of NaN, and 343 instead of 343.0."""
    if pd.isna(value):
        return ""
    if isinstance(value, float) and value == int(value):
        return str(int(value))
    return str(value)


class SleepApp:
    def __init__(self, root):
        self.root = root
        self.root.title("My Sleep Log")
        self.root.geometry("1320x760")
        self.df = analysis.load_dataframe()

        # Three tabs
        notebook = ttk.Notebook(root)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        data_tab = tk.Frame(notebook)
        analysis_tab = tk.Frame(notebook)
        add_tab = tk.Frame(notebook)
        notebook.add(data_tab, text="My data")
        notebook.add(analysis_tab, text="Questions and charts")
        notebook.add(add_tab, text="Add a row")

        self.make_data_tab(data_tab)
        self.make_analysis_tab(analysis_tab)
        self.make_add_tab(add_tab)

    # ---------- Tab 1: my data, searching and the SQL reports ----------

    def make_data_tab(self, tab):
        controls = tk.Frame(tab)
        controls.pack(fill=tk.X, pady=5)

        tk.Button(controls, text="Show all", command=self.show_all).pack(side=tk.LEFT, padx=5)

        tk.Label(controls, text="Date:").pack(side=tk.LEFT, padx=(20, 5))
        self.date_entry = tk.Entry(controls, width=12)
        self.date_entry.pack(side=tk.LEFT)
        tk.Button(controls, text="Find", command=self.find_day).pack(side=tk.LEFT, padx=5)

        tk.Label(controls, text="Alcohol:").pack(side=tk.LEFT, padx=(20, 5))
        self.alcohol_box = ttk.Combobox(controls, values=database.ALCOHOL_VALUES, state="readonly", width=8)
        self.alcohol_box.pack(side=tk.LEFT)
        self.alcohol_box.bind("<<ComboboxSelected>>", self.filter_alcohol)

        tk.Label(controls, text="SQL report:").pack(side=tk.LEFT, padx=(20, 5))
        self.report_box = ttk.Combobox(controls, values=list(database.REPORTS.keys()), state="readonly", width=32)
        self.report_box.pack(side=tk.LEFT)
        self.report_box.bind("<<ComboboxSelected>>", self.run_report)

        self.table_title = tk.Label(tab, font=("Arial", 12, "bold"))
        self.table_title.pack(anchor="w", padx=5)

        # The table, with a scrollbar on the right
        self.tree = ttk.Treeview(tab, show="headings")
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        scrollbar = tk.Scrollbar(tab, command=self.tree.yview)
        scrollbar.pack(side=tk.LEFT, fill=tk.Y)
        self.tree.config(yscrollcommand=scrollbar.set)

        self.show_all()

    def show_in_tree(self, title, table):
        """Show a DataFrame in the table."""
        self.table_title.config(text=f"{title} ({len(table)} rows)")
        # Remove the old rows
        for item in self.tree.get_children():
            self.tree.delete(item)
        # One column in the table for every column in the DataFrame
        self.tree.config(columns=list(table.columns))
        for column in table.columns:
            self.tree.heading(column, text=column)
            self.tree.column(column, width=90, anchor="center")
        for index, row in table.iterrows():
            self.tree.insert("", tk.END, values=[cell(value) for value in row])

    def show_all(self):
        self.show_in_tree("All my data", database.all_rows())

    def find_day(self):
        day = self.date_entry.get().strip()
        error = database.check_value("date", day)
        if error != "":
            messagebox.showerror("Find a day", error)
        else:
            self.show_in_tree(f"Row for {day}", database.find_day(day))

    def filter_alcohol(self, event):
        level = self.alcohol_box.get()
        self.show_in_tree(f"Nights with alcohol = {level}", database.nights_with_alcohol(level))

    def run_report(self, event):
        name = self.report_box.get()
        self.show_in_tree(name, database.run_query(database.REPORTS[name]))

    # ---------- Tab 2: my questions, with a table and a chart ----------

    def make_analysis_tab(self, tab):
        buttons = tk.Frame(tab)
        buttons.pack(side=tk.LEFT, fill=tk.Y, padx=5, pady=5)
        right = tk.Frame(tab)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Text box for the tables
        self.output = tk.Text(right, height=11, font=("Courier", 10))
        self.output.pack(fill=tk.X, padx=5, pady=5)

        # A matplotlib chart inside the window.
        # tight_layout=True fits the labels in again every time the chart is drawn
        self.figure = Figure(figsize=(8, 4.5), tight_layout=True)
        self.ax = self.figure.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.figure, master=right)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        self.add_button(buttons, "Summary", analysis.summary, analysis.chart_sleep_hours)
        self.add_button(buttons, "Q1: Workouts", analysis.workout_table, analysis.chart_workout)
        self.add_button(buttons, "Q2: Alcohol", analysis.alcohol_table, analysis.chart_alcohol)
        self.add_button(buttons, "Q3: Mood", analysis.mood_table, analysis.chart_mood)
        self.add_button(buttons, "Q3: Energy", analysis.energy_table, analysis.chart_mood)
        self.add_button(buttons, "Day of the week", analysis.day_table, analysis.chart_days)
        self.add_button(buttons, "Sleep every night", None, analysis.chart_sleep_over_time)
        tk.Button(buttons, text="Save all charts", width=20, command=self.save_charts).pack(pady=(20, 3))

        self.show_result("Summary", analysis.summary, analysis.chart_sleep_hours)

    def add_button(self, frame, text, table_function, chart_function):
        """A button that shows a table and a chart when it is clicked."""
        command = lambda: self.show_result(text, table_function, chart_function)
        tk.Button(frame, text=text, width=20, command=command).pack(pady=3)

    def show_result(self, title, table_function, chart_function):
        """Put a table in the text box, then draw a chart: clear, plot, draw."""
        self.output.delete("1.0", tk.END)
        self.output.insert(tk.END, title + "\n\n")
        if table_function is not None:
            self.output.insert(tk.END, table_function(self.df).to_string())

        self.ax.clear()
        chart_function(self.df, self.ax)
        self.canvas.draw()

    def save_charts(self):
        analysis.save_all_charts(self.df)
        messagebox.showinfo("Charts", "All charts saved in the images folder")

    # ---------- Tab 3: add a new row ----------

    def make_add_tab(self, tab):
        form = tk.Frame(tab)
        form.pack(padx=20, pady=20, anchor="nw")
        tk.Label(form, text="Leave a value empty if you didn't record it (e.g. tonight's sleep).").grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))

        # One label + entry box for every column. The boxes go in a dictionary: column -> box
        self.entries = {}
        for i, column in enumerate(database.COLUMNS, start=1):
            tk.Label(form, text=column).grid(row=i, column=0, sticky="w", pady=3)
            if column == "alcohol":
                box = ttk.Combobox(form, values=database.ALCOHOL_VALUES, width=17)
            else:
                box = tk.Entry(form, width=20)
            box.grid(row=i, column=1, sticky="w", pady=3)
            tk.Label(form, text=database.HINTS[column], fg="grey").grid(row=i, column=2, sticky="w", padx=10)
            self.entries[column] = box

        self.entries["date"].insert(0, str(date.today()))
        tk.Button(form, text="Save row", command=self.save_row, bg="green", fg="white").grid(
            row=len(database.COLUMNS) + 1, column=1, pady=15)

    def save_row(self):
        values = {}
        for column, box in self.entries.items():
            values[column] = box.get().strip().lower()

        problems = database.add_row(values)
        if len(problems) > 0:
            messagebox.showerror("Row not saved", "\n".join(problems))
            return

        messagebox.showinfo("Saved", f"Row for {values['date']} saved")
        for box in self.entries.values():
            box.delete(0, tk.END)
        self.entries["date"].insert(0, str(date.today()))
        self.df = analysis.load_dataframe()     # load again so the analysis includes the new row
        self.show_all()


def main() -> None:
    try:
        database.load_database()
    except FileNotFoundError:
        print(f"Can't find {database.CSV_FILE}. Run this from the project folder.")
        return
    root = tk.Tk()
    SleepApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
