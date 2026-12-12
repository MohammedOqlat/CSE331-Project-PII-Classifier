"""
generate_records.py - creates data/records_university.csv: 200 FICTIONAL students.

Nothing here comes from real people: every value is drawn at random from the short lists below,
with a fixed seed, so running the script again gives exactly the same file (NFR-01).

Run from the repository root:   python data/generate_records.py
"""
import csv
import random
from pathlib import Path

random.seed(331)          # fixed seed -> reproducible

N = 200
BIRTH_YEARS = [2002, 2003, 2004, 2005, 2006]
GENDERS = ["female", "male"]
DEPARTMENTS = ["Computer Science", "Cybersecurity", "Data Science",
               "Information Technology", "Software Engineering"]
CITIES = ["Irbid", "Amman", "Zarqa", "Ramtha", "Jerash"]
GPA_BANDS = ["below_2.0", "2.0_2.9", "3.0_3.5", "3.6_4.0"]

out = Path(__file__).resolve().parent / "records_university.csv"
with open(out, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f, lineterminator="\n")
    writer.writerow(["record_id", "birth_year", "gender", "department", "residence_city", "gpa_band"])
    for i in range(1, N + 1):
        writer.writerow([
            f"SYN-R-{i:04d}",
            random.choice(BIRTH_YEARS),
            random.choice(GENDERS),
            random.choice(DEPARTMENTS),
            random.choices(CITIES, weights=[5, 5, 3, 1, 1])[0],   # some cities are rarer
            random.choice(GPA_BANDS),
        ])
print(f"wrote {N} synthetic records to {out}")
