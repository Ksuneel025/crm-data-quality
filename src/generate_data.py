"""
generate_data.py
----------------
Generates a realistic synthetic CRM dataset for testing the Data Quality Framework.
NO real personal data is used. All records are entirely fabricated.
"""

import pandas as pd
import numpy as np
import random
import string
import re
from pathlib import Path
from datetime import datetime, timedelta

OUTPUT_DIR = Path(__file__).parent.parent / "data" / "synthetic"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

random.seed(42)
np.random.seed(42)

N_RECORDS = 2000  # Number of synthetic service user records

# --- Reference data ---
FIRST_NAMES = ["James", "Oliver", "Harry", "Jack", "George", "Noah", "Charlie", "Jacob",
               "Alfie", "Freddie", "Amelia", "Olivia", "Isla", "Ava", "Emily", "Sophia",
               "Grace", "Lily", "Mia", "Freya", "Mohammed", "Priya", "Aisha", "Arjun",
               "Fatima", "Leon", "Chloe", "Dylan", "Niamh", "Callum"]

LAST_NAMES = ["Smith", "Jones", "Williams", "Taylor", "Brown", "Davies", "Evans", "Wilson",
              "Thomas", "Roberts", "Johnson", "Lewis", "Walker", "Robinson", "Wood", "Harris",
              "Martin", "Jackson", "Thompson", "White", "Patel", "Ahmed", "Khan", "Singh",
              "Ali", "Murphy", "O'Brien", "Hughes", "Clarke", "Morgan"]

UK_POSTCODES = ["CF10 1AB", "CF24 0AB", "LL11 1AA", "SA1 1AB", "NP10 8XG",
                "CF3 0EF", "CF14 3LZ", "CF5 2YB", "SA4 4AB", "LL57 2DG",
                "CF31 1AB", "NP19 0AA", "CF47 0AA", "SA15 1AB", "CF72 8AB"]

INVALID_POSTCODES = ["INVALID", "12345", "ABC XYZ", "SW1", ""]

STATUSES = ["Active", "Inactive", "Pending", "Closed", "Review"]
GENDERS = ["Male", "Female", "Non-binary", "Prefer not to say", "Unknown"]
INVALID_GENDERS = ["M", "F", "male", "FEMALE", "N/A", ""]
CONTACT_PREFS = ["Email", "Phone", "Post", "None"]
SERVICE_TYPES = ["Adult Social Care", "Children's Services", "Mental Health", "Housing", "Disability"]


def random_date(start_year: int, end_year: int) -> datetime:
    start = datetime(start_year, 1, 1)
    end = datetime(end_year, 12, 31)
    return start + timedelta(days=random.randint(0, (end - start).days))


def generate_nhs_number(valid: bool = True) -> str:
    """Generate a 10-digit NHS number (simplified — not Mod11 validated for synthetic data)."""
    if not valid:
        return str(random.randint(100, 999))   # Clearly invalid short number
    return "".join([str(random.randint(0, 9)) for _ in range(10)])


def generate_email(first: str, last: str, valid: bool = True) -> str:
    if not valid:
        return random.choice(["notanemail", "missing@", "@nodomain.com", ""])
    domains = ["gmail.com", "hotmail.co.uk", "outlook.com", "yahoo.co.uk", "btinternet.com"]
    return f"{first.lower()}.{last.lower()}{random.randint(1,99)}@{random.choice(domains)}"


def introduce_quality_issues(df: pd.DataFrame) -> pd.DataFrame:
    """
    Deliberately introduce data quality issues into a proportion of records.
    This makes the framework have real issues to find and report.
    """
    n = len(df)

    # 5% missing first names
    idx = df.sample(frac=0.05).index
    df.loc[idx, "first_name"] = None

    # 4% missing dates of birth
    idx = df.sample(frac=0.04).index
    df.loc[idx, "date_of_birth"] = None

    # 8% invalid postcodes
    idx = df.sample(frac=0.08).index
    df.loc[idx, "postcode"] = [random.choice(INVALID_POSTCODES) for _ in range(len(idx))]

    # 6% invalid email where contact_pref = Email
    email_pref = df[df["contact_preference"] == "Email"].sample(frac=0.06).index
    df.loc[email_pref, "email"] = [generate_email("x", "y", valid=False) for _ in range(len(email_pref))]

    # 3% duplicate NHS numbers
    dup_sample = df.sample(frac=0.03)
    for idx in dup_sample.index:
        # Copy NHS number from another random record
        df.loc[idx, "nhs_number"] = df.sample(1)["nhs_number"].values[0]

    # 10% not updated in over 24 months
    old_date = datetime.now() - timedelta(days=800)
    idx = df.sample(frac=0.10).index
    df.loc[idx, "last_updated"] = old_date - timedelta(days=random.randint(0, 500))

    # 5% invalid gender values
    idx = df.sample(frac=0.05).index
    df.loc[idx, "gender"] = [random.choice(INVALID_GENDERS) for _ in range(len(idx))]

    # 4% missing phone where contact_pref = Phone
    phone_pref = df[df["contact_preference"] == "Phone"].sample(frac=0.04).index
    df.loc[phone_pref, "phone"] = None

    # 2% date of birth after created date (impossible)
    idx = df.sample(frac=0.02).index
    df.loc[idx, "date_of_birth"] = df.loc[idx, "created_date"] + timedelta(days=30)

    return df


def generate_dataset(n: int = N_RECORDS) -> pd.DataFrame:
    records = []
    used_ids = set()

    for i in range(n):
        record_id = f"SU{str(i+1).zfill(6)}"
        first = random.choice(FIRST_NAMES)
        last = random.choice(LAST_NAMES)
        dob = random_date(1940, 2005)
        created = random_date(2015, 2022)
        last_updated = created + timedelta(days=random.randint(0, 730))
        review_date = last_updated + timedelta(days=random.randint(180, 730))
        contact_pref = random.choice(CONTACT_PREFS)

        records.append({
            "record_id":         record_id,
            "first_name":        first,
            "last_name":         last,
            "date_of_birth":     dob.strftime("%Y-%m-%d"),
            "gender":            random.choice(GENDERS),
            "postcode":          random.choice(UK_POSTCODES),
            "email":             generate_email(first, last, valid=True),
            "phone":             f"07{random.randint(100000000, 999999999)}",
            "contact_preference": contact_pref,
            "nhs_number":        generate_nhs_number(valid=True),
            "status":            random.choice(STATUSES),
            "service_type":      random.choice(SERVICE_TYPES),
            "created_date":      created.strftime("%Y-%m-%d"),
            "last_updated":      last_updated.strftime("%Y-%m-%d %H:%M:%S"),
            "review_date":       review_date.strftime("%Y-%m-%d"),
            "assigned_worker":   f"SW{str(random.randint(1,50)).zfill(3)}",
        })

    df = pd.DataFrame(records)
    df = introduce_quality_issues(df)
    return df


if __name__ == "__main__":
    print(f"Generating {N_RECORDS} synthetic CRM records...")
    df = generate_dataset(N_RECORDS)
    output_path = OUTPUT_DIR / "crm_synthetic.csv"
    df.to_csv(output_path, index=False)
    print(f"Dataset saved to: {output_path}")
    print(f"Shape: {df.shape}")
    print(f"\nSample:\n{df.head(3).to_string()}")
