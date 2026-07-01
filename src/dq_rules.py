"""
dq_rules.py
-----------
Library of data quality rule functions.
Each rule returns a boolean Series: True = PASS, False = FAIL.
"""

import pandas as pd
import numpy as np
import re
from datetime import datetime, timedelta

VALID_GENDERS = ["Male", "Female", "Non-binary", "Prefer not to say", "Unknown"]
VALID_STATUSES = ["Active", "Inactive", "Pending", "Closed", "Review"]
UK_POSTCODE_REGEX = r"^[A-Z]{1,2}\d[A-Z\d]?\s?\d[A-Z]{2}$"
EMAIL_REGEX = r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$"

TODAY = datetime.now()
MAX_AGE_YEARS = 120
MIN_DOB = TODAY - timedelta(days=MAX_AGE_YEARS * 365)


# ============================================================
# COMPLETENESS RULES
# ============================================================

def rule_C001_first_name_not_null(df: pd.DataFrame) -> pd.Series:
    """C001: first_name must not be null or blank."""
    return df["first_name"].notna() & (df["first_name"].astype(str).str.strip() != "")


def rule_C002_last_name_not_null(df: pd.DataFrame) -> pd.Series:
    """C002: last_name must not be null or blank."""
    return df["last_name"].notna() & (df["last_name"].astype(str).str.strip() != "")


def rule_C003_dob_not_null(df: pd.DataFrame) -> pd.Series:
    """C003: date_of_birth must not be null."""
    return df["date_of_birth"].notna()


def rule_C004_postcode_not_null(df: pd.DataFrame) -> pd.Series:
    """C004: postcode must not be null."""
    return df["postcode"].notna() & (df["postcode"].astype(str).str.strip() != "")


def rule_C005_email_if_email_pref(df: pd.DataFrame) -> pd.Series:
    """C005: email must not be null when contact_preference is 'Email'."""
    is_email_pref = df["contact_preference"] == "Email"
    has_email = df["email"].notna() & (df["email"].astype(str).str.strip() != "")
    return ~is_email_pref | has_email   # Only fails for Email-pref rows with no email


def rule_C006_phone_if_phone_pref(df: pd.DataFrame) -> pd.Series:
    """C006: phone must not be null when contact_preference is 'Phone'."""
    is_phone_pref = df["contact_preference"] == "Phone"
    has_phone = df["phone"].notna() & (df["phone"].astype(str).str.strip() != "")
    return ~is_phone_pref | has_phone


# ============================================================
# VALIDITY RULES
# ============================================================

def rule_V001_postcode_format(df: pd.DataFrame) -> pd.Series:
    """V001: postcode must match UK postcode format."""
    def is_valid(val):
        if pd.isna(val):
            return False
        return bool(re.match(UK_POSTCODE_REGEX, str(val).strip().upper()))
    return df["postcode"].apply(is_valid)


def rule_V002_email_format(df: pd.DataFrame) -> pd.Series:
    """V002: email must match valid format."""
    def is_valid(val):
        if pd.isna(val) or str(val).strip() == "":
            return True   # Blank email only fails completeness rules
        return bool(re.match(EMAIL_REGEX, str(val).strip()))
    return df["email"].apply(is_valid)


def rule_V003_dob_valid(df: pd.DataFrame) -> pd.Series:
    """V003: date_of_birth must be a real date, not in future, not > 120 years ago."""
    def is_valid(val):
        if pd.isna(val):
            return False
        try:
            d = pd.to_datetime(val)
            return MIN_DOB <= d <= TODAY
        except Exception:
            return False
    return df["date_of_birth"].apply(is_valid)


def rule_V005_gender_valid(df: pd.DataFrame) -> pd.Series:
    """V005: gender must be in the allowed values list."""
    return df["gender"].isin(VALID_GENDERS)


def rule_V006_status_valid(df: pd.DataFrame) -> pd.Series:
    """V006: status must be in the allowed values list."""
    return df["status"].isin(VALID_STATUSES)


# ============================================================
# UNIQUENESS RULES
# ============================================================

def rule_U001_record_id_unique(df: pd.DataFrame) -> pd.Series:
    """U001: record_id must be unique."""
    return ~df["record_id"].duplicated(keep=False)


def rule_U002_nhs_number_unique(df: pd.DataFrame) -> pd.Series:
    """U002: nhs_number must be unique (one record per NHS number)."""
    return ~df["nhs_number"].duplicated(keep=False)


def rule_U003_email_unique(df: pd.DataFrame) -> pd.Series:
    """U003: email should be unique — flag duplicates for review."""
    has_email = df["email"].notna() & (df["email"].astype(str).str.strip() != "")
    is_dup = df["email"].duplicated(keep=False)
    return ~(has_email & is_dup)


# ============================================================
# TIMELINESS RULES
# ============================================================

def rule_T001_updated_within_24_months(df: pd.DataFrame) -> pd.Series:
    """T001: last_updated must be within the last 24 months."""
    cutoff = TODAY - timedelta(days=730)
    def is_recent(val):
        if pd.isna(val):
            return False
        try:
            return pd.to_datetime(val) >= cutoff
        except Exception:
            return False
    return df["last_updated"].apply(is_recent)


def rule_T002_review_not_overdue(df: pd.DataFrame) -> pd.Series:
    """T002: review_date must not be overdue by more than 6 months."""
    overdue_cutoff = TODAY - timedelta(days=180)
    def is_ok(val):
        if pd.isna(val):
            return False
        try:
            return pd.to_datetime(val) >= overdue_cutoff
        except Exception:
            return False
    return df["review_date"].apply(is_ok)


def rule_T003_created_not_future(df: pd.DataFrame) -> pd.Series:
    """T003: created_date must not be in the future."""
    def is_ok(val):
        if pd.isna(val):
            return True
        try:
            return pd.to_datetime(val) <= TODAY
        except Exception:
            return True
    return df["created_date"].apply(is_ok)


# ============================================================
# CONSISTENCY RULES
# ============================================================

def rule_K002_dob_before_created(df: pd.DataFrame) -> pd.Series:
    """K002: date_of_birth must be before created_date."""
    def is_ok(row):
        try:
            dob = pd.to_datetime(row["date_of_birth"])
            created = pd.to_datetime(row["created_date"])
            return dob < created
        except Exception:
            return True   # Can't check if dates are unparseable
    return df.apply(is_ok, axis=1)


# ============================================================
# RULE REGISTRY
# ============================================================

RULES = {
    # (rule_function, category, severity, description)
    "C001": (rule_C001_first_name_not_null, "Completeness", "High",   "first_name must not be null"),
    "C002": (rule_C002_last_name_not_null,  "Completeness", "High",   "last_name must not be null"),
    "C003": (rule_C003_dob_not_null,        "Completeness", "High",   "date_of_birth must not be null"),
    "C004": (rule_C004_postcode_not_null,   "Completeness", "Medium", "postcode must not be null"),
    "C005": (rule_C005_email_if_email_pref, "Completeness", "High",   "email required when contact_preference = Email"),
    "C006": (rule_C006_phone_if_phone_pref, "Completeness", "High",   "phone required when contact_preference = Phone"),
    "V001": (rule_V001_postcode_format,     "Validity",     "Medium", "postcode must match UK format"),
    "V002": (rule_V002_email_format,        "Validity",     "Medium", "email must be valid format"),
    "V003": (rule_V003_dob_valid,           "Validity",     "High",   "date_of_birth must be real, not future, not >120yr"),
    "V005": (rule_V005_gender_valid,        "Validity",     "Low",    "gender must be in allowed list"),
    "V006": (rule_V006_status_valid,        "Validity",     "Medium", "status must be in allowed list"),
    "U001": (rule_U001_record_id_unique,    "Uniqueness",   "High",   "record_id must be unique"),
    "U002": (rule_U002_nhs_number_unique,   "Uniqueness",   "High",   "nhs_number must be unique"),
    "U003": (rule_U003_email_unique,        "Uniqueness",   "Medium", "email should be unique"),
    "T001": (rule_T001_updated_within_24_months, "Timeliness", "Medium", "last_updated within 24 months"),
    "T002": (rule_T002_review_not_overdue,  "Timeliness",   "High",   "review_date not overdue by >6 months"),
    "T003": (rule_T003_created_not_future,  "Timeliness",   "High",   "created_date must not be in future"),
    "K002": (rule_K002_dob_before_created,  "Consistency",  "High",   "date_of_birth must be before created_date"),
}
