# Data Centric Programming Assignment 2026

Name: Matej Palata

Student number: A00043164

- [Assignment Brief](https://github.com/skooter500/dcp26-assignment/blob/main/dataset_assignment.md)

# Questions

What I want my data to answer:

1. Do I get more deep sleep on nights after I work out, and does a longer workout make a difference?
2. How does alcohol (none / light / party) affect how long and how well I sleep?
3. Does more sleep (or more deep and REM sleep) mean a better mood and more energy the next day? (compares each day with the previous row's sleep)

# Data Dictionary

Data file: `data/my_data.csv`

One row per day, from the morning until the next morning. A row contains everything from that day (workout, alcohol, meals, mood, energy) followed by the sleep that night. If I go to bed after midnight, that sleep still belongs to the previous day's row.

| Column       | Type              | Units                | How it is measured                                                                                  |
| ------------ | ----------------- | -------------------- | --------------------------------------------------------------------------------------------------- |
| date         | date (YYYY-MM-DD) | -                    | The day the row describes. The sleep is the night that follows it                                   |
| bedtime      | time (HH:MM, 24h) | -                    | Time I went to bed with the lights off, read from my Apple Watch (Sleep app). Can be after midnight |
| wake_time    | time (HH:MM, 24h) | -                    | Time I woke up the next morning, read from my Apple Watch (Sleep app)                               |
| sleep_mins   | numeric (integer) | minutes              | Total time asleep, as shown by my Apple Watch (Sleep app)                                           |
| deep_mins    | numeric (integer) | minutes              | Deep sleep, as shown by my Apple Watch (Sleep app)                                                  |
| rem_mins     | numeric (integer) | minutes              | REM sleep, as shown by my Apple Watch (Sleep app)                                                   |
| workout_mins | numeric (integer) | minutes              | Total workout time that day, timed with my Apple Watch. 0 if no workout                             |
| alcohol      | categorical       | none / light / party | Alcohol that day/evening. none = 0 drinks, light = 1–2 drinks, party = 3+ drinks                    |
| meals        | numeric (integer) | count                | Number of proper meals eaten that day. Snacks do not count                                          |
| mood         | numeric (integer) | 1–5                  | My overall mood that day, rated in the evening (scale below)                                        |
| energy       | numeric (integer) | 1–5                  | My overall energy that day, rated in the evening (scale below)                                      |

Rating scales:

| Score | Mood      | Energy                           |
| ----- | --------- | -------------------------------- |
| 1     | Very bad  | Exhausted, struggled to function |
| 2     | Bad       | Tired most of the day            |
| 3     | Neutral   | Normal                           |
| 4     | Good      | Energetic most of the day        |
| 5     | Very good | Full of energy all day           |

Measurement rules:

- **Evening:** before bed, I record that day's workout, meals, mood and energy (and alcohol if I already know it).
- **Morning:** right after waking, I read last night's sleep values from the Sleep app on my Apple Watch / iPhone and type them by hand into the previous day's row, plus alcohol if I didn't record it the night before. I do not export data from the app.
- I commit the CSV to GitHub every day.
- If I miss a value (for example, I forgot to wear the tracker), I leave it empty and write why in the diary. I never fill it in later from memory. (yea right)
- Time in bed and sleep efficiency are not recorded. They are calculated in code from bedtime, wake_time and sleep_mins.

# Description of the project

I track my sleep every night, along with things that might affect it (working out, alcohol, meals) and how I feel the next day (mood, energy). I want to find out what actually helps or hurts my sleep, and whether better sleep really makes my days better.

# Data collection

## Photos

![Me logging my sleep data](images/datalogging.jpeg)

## Diary

| Date       | Note                                                                                                                                            |
| ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-11-10 | finally made a py script to help me log my stats, hopefully daily commits from now                                                              |
| 2026-11-14 | sleeplog evening                                                                                                                                |
| 2026-11-20 | i am in egypt travelling and couldnt commit but have data offline, will fill in retrospectively ik its prohibited by the assingment but oh well |
| 2026-11-23 | yesterday i was sick unfortunately so forgot to commit                                                                                          |

## Reflection

it is imo an interesting idea but I just don't have enough data to make any meaningful predictions, which is in my mind the main purpose of this tool.

## Instructions for use

you need python 3 installed. sqlite3 and tkinter already come with python so you only have to install pandas and matplotlib:

pip install pandas matplotlib
then open a terminal in the project folder (the one with the data folder in it, otherwise it cant find the csv) and run:

python gui.py
the window has 3 tabs:

1.: the My data tab shows every row from the database. you can search for one date, pick an alcohol level to only see those nights, or pick one of the sql reports from the dropdown.

2.: the Questions and charts tab has a button for each of my questions (plus a summary, day of the week and my sleep every night). each button shows a table and a chart under it. the Save all charts button saves every chart as a picture into the images folder, thats where the charts in this readme come from.

3.: the Add a row tab is a form for adding a new day. you can leave stuff empty if you didnt record it yet (like tonights sleep). it checks every value before saving and tells you whats wrong if something is off, like mood 9 or a date that already has a row. then it adds the row to the end of the csv and loads the database again.

you can also run python database.py on its own, it just loads the database and prints all the sql reports in the terminal.

## How it works:

the app is 3 python files and the data goes through them like this:

my_data.csv -> database.py -> sleep.db -> analysis.py -> gui.py
the csv is the main copy of my data. every time the app starts it reads the csv again and fills the database from it.

database.py reads the csv with pandas and checks every single value before it goes into the database. dates have to be real dates, times have to be real 24 hour times, alcohol has to be none, light or party, and every number has to be a whole number inside its limits (mood 1-5, sleep 0-900 mins etc). bedtime also cant be in the middle of the day (10:00 to 18:00), thats the check that found my two 12 hour time typos. if a value is wrong it prints a warning and leaves it empty. the rows you type into the app get checked by the same function so the rules are the same everywhere.

missing values stay empty (NULL) and not 0, because 0 mins of sleep would drag all the averages down. sql AVG and pandas mean just skip the empty ones.

it also works out 3 columns i dont record myself: the day of the week, time in bed (bedtime to wake time, +24 hours if i went to bed before midnight) and sleep efficiency (asleep / in bed). efficiency over 100% is impossible so then it leaves it empty and prints a warning, it did that for 11-12 and 11-16.

the table has a type for every column (TEXT, INTEGER, REAL) and date is the primary key so there can only be one row per day.

the sql queries are:

1.: averages for each alcohol level (GROUP BY, AVG, COUNT, ORDER BY)

2.: days i worked out (WHERE, ORDER BY)

3.: my 5 longest sleeps (ORDER BY DESC, LIMIT 5)

4.: overall averages, nights under 6 hours and rows with missing values

5.: finding one date and filtering by alcohol level. these use ? placeholders so whatever you type in cant break the sql

analysis.py loads the table into a pandas dataframe with read_sql_query. the main thing in there is group_table() which does a groupby and mean for each question, counts how many rows each average is from, and puts the groups in a normal order (monday to sunday, none light party) instead of alphabetical. for question 3 i need the sleep from the night before, but in my csv thats in the row above, so the code copies it down but only if the row above is actually the day before, otherwise a missing day would pair up the wrong nights. there are 6 charts and each chart function draws onto an axes you give it, so the same function works in the window and when saving to a png.

gui.py is the tkinter window, a Notebook with 3 tabs. the tables go in a Treeview and the charts get drawn inside the window with FigureCanvasTkAgg (clear the axes, draw the new chart, redraw the canvas). bad input shows an error popup instead of crashing.

![The My data tab](images/mainview.png)

![The Questions and charts tab](images/chartsview.png)

![The Add a row tab](images/adddataview.png)

## Findings

this is all from 17 rows (2026-11-10 to 2026-11-27) so take it with a grain of salt. on average i sleep 7.5 hours, my shortest night was 4.7 hours (11-20) and my longest 10.5 hours (11-14).

![My sleep every night](images/sleep_over_time.png)

![How long I usually sleep](images/sleep_hours.png)

1. Do I get more deep sleep on nights after I work out?
   day nights avg deep sleep avg total sleep
   rest day 10 49 min 7.6 h
   under 60 min 1 37 min 6.2 h
   60+ min 3 54 min 7.8 h
   not really. on my 4 workout days i got 50 mins of deep sleep on average, which is basically the same as rest days (49). two of the workout nights had some of my best deep sleep (62 and 60 mins) and the other two some of my worst (37 and 41), but on those two i went to bed really late (03:38 and 02:57) and slept less than 6.5 hours, so imo deep sleep has more to do with how long i sleep than with working out. only 4 workouts tho so i cant really say anything about longer workouts.

![Q1 chart](images/q1_workout.png)

2. How does alcohol affect how long and how well I sleep?
   alcohol nights avg sleep avg deep avg REM
   none 10 7.6 h 53 min 72 min
   light 6 7.3 h 50 min 68 min
   on light nights i slept about 15 mins less and had about 3 mins less deep and 3-4 mins less REM, which is tiny. i never had a party night so i have no idea what a proper night out does. some of the light nights were also when i was travelling in egypt so it could just as well be the travelling.

![Q2 chart](images/q2_alcohol.png)

3. Does more sleep mean a better mood and more energy the next day?
   energy next day days sleep the night before deep REM
   1 3 6.7 h 34 min 49 min
   2 4 6.7 h 53 min 62 min
   3 4 7.5 h 57 min 76 min
   4 3 9.6 h 65 min 90 min
   for energy yes, this is the clearest thing in my data. the more i slept the night before the more energy i had, and the same goes for deep and REM. on my energy 4 days i had slept almost 3 hours more than on my energy 1 days.

for mood no. my mood was a 4 on 11 of the 15 days i rated it, and before mood 2 days i slept about the same as before mood 4 days (7.6 vs 7.5 hours), so i guess my mood depends on other stuff more than sleep.

![Q3 chart](images/q3_mood_energy.png)

day of the week
saturday nights i slept the most (8.8 h on average) and friday nights the least (6.2 h). thursday was my lowest energy day (1.7). theres only 1 to 3 rows for each day though so this could be pure chance.

![Day of the week chart](images/day_of_week.png)

limits
17 rows isnt a lot and some groups are tiny (4 workout days, 6 light nights, 0 party nights). this only shows what goes together and not what causes what, like maybe i just sleep longer on days im less busy anyway. deep and REM are apple watch estimates, and some values were filled in late (see the diary).

| Files                  | What it is                                                     | Source        |
| ---------------------- | -------------------------------------------------------------- | ------------- |
| data/my_data.csv       | my sleep data, recorded by hand every day                      | Self recorded |
| database.py            | reads, checks and cleans the csv into sqlite + the sql queries | self written  |
| analysis.py            | pandas analysis and the matplotlib charts                      | self written  |
| gui.py                 | the tkinter window, run this one                               | self written  |
| images/\*.png (charts) | charts saved by the app with the Save all charts button        | code          |
| images/ (photos)       | photos of me collecting data                                   | My photos     |
| README.md              | this file                                                      | Self written  |
| .gitignore             | stops git from uploading the database and cache files          | claude        |

# References

- tkinter playlist on youtube
- mosh hamedani's Python for developers course
- claude for consulting

# What I am most proud of in the assignment

the custom ios shortcut that sends the health data recorded from my watch to Docker on my laptop, which claude can read and I can then make educated guesses about my life that way with claude's broad insight.

unfortunately i can't read so I figured too late that I can't use a tool like that for this assignment AND the script which was supposed to send the commits to github was broken for the first 10 days of the assignment which i didnt even notice which caused me to lose a bunch of data and therefore marks for the assignment. but the tool works most of the time so still pretty cool.

# What I learned

1.: its a pretty good idea to start doing stuff early, here I am at the 25th of November with only 14 rows of data (despite it being imo high quality data) when I could have had at least 25.
