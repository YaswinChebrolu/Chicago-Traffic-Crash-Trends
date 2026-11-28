"""Clean the Chicago Traffic Crashes data.

Run from the repo root: py src/clean_data.py
Input: data/raw_crashes.csv (download from the Chicago Data Portal)
Output: data/cleaned_crashes.csv.gz
"""
import pandas as pd

RAW_PATH = "data/raw_crashes.csv"
OUT_PATH = "data/cleaned_crashes.csv.gz"

df = pd.read_csv(RAW_PATH, low_memory=False)
df.columns = df.columns.str.lower()
rows_raw = len(df)

# Parse dates with an explicit format, which is much faster
first_date = str(df["crash_date"].iloc[0])
if "T" in first_date:
    date_format = "ISO8601"
else:
    date_format = "%m/%d/%Y %I:%M:%S %p"
df["crash_date"] = pd.to_datetime(df["crash_date"], format=date_format)
df["crash_year"] = df["crash_date"].dt.year

# Remove duplicates and turn UNKNOWN into blanks
df = df.drop_duplicates(subset="crash_record_id")
df = df.replace("UNKNOWN", pd.NA)

# Impossible coordinates and speed limits become blanks
bad_loc = (df["latitude"] == 0) | (df["longitude"] == 0)
df.loc[bad_loc, ["latitude", "longitude"]] = pd.NA

df["posted_speed_limit"] = pd.to_numeric(df["posted_speed_limit"], errors="coerce")
df.loc[~df["posted_speed_limit"].between(5, 70), "posted_speed_limit"] = pd.NA

# Drop rows with no injury information
df = df.dropna(subset=["most_severe_injury"])

for c in ["injuries_fatal", "injuries_incapacitating", "injuries_total"]:
    df[c] = df[c].fillna(0)

# New columns
df["severe"] = ((df["injuries_fatal"] + df["injuries_incapacitating"]) > 0).astype(int)
df["any_injury"] = (df["injuries_total"] > 0).astype(int)
df["hit_and_run"] = (df["hit_and_run_i"] == "Y").astype(int)

# Keep 2018 onward (earlier years look incompletely reported)
rows_before_year_filter = len(df)
df = df[df["crash_year"] >= 2018].reset_index(drop=True)
df.to_csv(OUT_PATH, index=False)

print("Raw rows:", rows_raw)
print("After removing duplicates and missing injury:", rows_before_year_filter)
print("After keeping 2018 onward:", len(df))
print("Severe share:", round(df["severe"].mean(), 4))
print("Saved to", OUT_PATH)