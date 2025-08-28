from __future__ import annotations

import os
from datetime import datetime, date
from typing import Dict, Optional

import pandas as pd


def ensure_logs_dir() -> str:
	logs_dir = os.path.join(os.getcwd(), "logs")
	if not os.path.isdir(logs_dir):
		os.makedirs(logs_dir, exist_ok=True)
	return logs_dir


def append_audit_log(event: str, details: Dict[str, object]) -> None:
	logs_dir = ensure_logs_dir()
	path = os.path.join(logs_dir, "audit.log")
	stamp = datetime.utcnow().isoformat() + "Z"
	line = f"{stamp}\t{event}\t{details}\n"
	with open(path, "a", encoding="utf-8") as f:
		f.write(line)


def verify_patient_by_criteria(df: pd.DataFrame, criteria: Dict[str, str]) -> pd.DataFrame:
	"""Verify patient by criteria and return unique patient profiles (not individual prescriptions)."""
	filtered = df.copy()
	for col, raw_value in criteria.items():
		if not raw_value:
			continue
		if col not in filtered.columns:
			continue
		if col.lower() == "dob":
			user_date = parse_user_dob(raw_value)
			if user_date is None:
				# If unparsable, skip filtering by dob
				continue
			dob_series = pd.to_datetime(filtered[col], errors="coerce").dt.date
			filtered = filtered[dob_series == user_date]
		else:
			series = filtered[col].astype(str).str.strip().str.lower()
			value = str(raw_value).strip().lower()
			filtered = filtered[series == value]
	
	# Group by patient_id to get unique patients, not individual prescriptions
	if "patient_id" in filtered.columns:
		# Get the first row for each unique patient (contains patient info)
		unique_patients = filtered.groupby("patient_id").first().reset_index()
		return unique_patients
	else:
		# Fallback: group by name if no patient_id column
		if "name" in filtered.columns:
			unique_patients = filtered.groupby("name").first().reset_index()
			return unique_patients
		return filtered


def get_patient_prescriptions(df: pd.DataFrame, patient_id: str) -> pd.DataFrame:
	"""Get all prescriptions for a specific patient."""
	if df is None or "patient_id" not in df.columns:
		return pd.DataFrame()
	return df[df["patient_id"] == patient_id].copy()


def get_patient_prescriptions_by_name(df: pd.DataFrame, name: str, dob: str) -> pd.DataFrame:
	"""Get all prescriptions for a patient by name and DOB."""
	if df is None:
		return pd.DataFrame()
	
	# Parse DOB for comparison
	user_date = parse_user_dob(dob)
	if user_date is None:
		return pd.DataFrame()
	
	# Filter by name and DOB
	mask = (
		(df["name"].astype(str).str.strip().str.lower() == name.strip().lower()) &
		(pd.to_datetime(df["dob"], errors="coerce").dt.date == user_date)
	)
	return df[mask].copy()


def _digits_only(value: str) -> str:
	return "".join([ch for ch in str(value) if ch.isdigit()])


def disambiguate_by_contact(
	df: pd.DataFrame,
	phone_hint: Optional[str] = None,
	address_hint: Optional[str] = None,
) -> pd.DataFrame:
	"""Further narrow down matches using phone (last digits accepted) or address substring.

	- phone_hint: if provided, we match by suffix on normalized digits (e.g., last 4)
	- address_hint: case-insensitive substring match
	Returns the filtered DataFrame (may still have multiple rows if insufficient info).
	"""
	result = df.copy()
	if phone_hint and "phone" in result.columns:
		needle = _digits_only(phone_hint)
		if needle:
			phone_series = result["phone"].astype(str).map(_digits_only)
			result = result[phone_series.str.endswith(needle, na=False)]
	if address_hint and "address" in result.columns:
		needle_addr = str(address_hint).strip().lower()
		if needle_addr:
			addr_series = result["address"].astype(str).str.lower()
			result = result[addr_series.str.contains(needle_addr, na=False)]
	return result


def parse_user_dob(dob_input: str) -> Optional[date]:
	"""Parse DOB provided as MMDDYYYY or MMDDYY into a date.

	- Accepts digits with or without separators; ignores non-digits.
	- Two-digit years: 00-24 -> 2000-2024; 25-99 -> 1900-1999.
	"""
	s = _digits_only(dob_input)
	if len(s) == 8:
		mm, dd, yyyy = int(s[0:2]), int(s[2:4]), int(s[4:8])
		try:
			return date(yyyy, mm, dd)
		except Exception:
			return None
	if len(s) == 6:
		mm, dd, yy = int(s[0:2]), int(s[2:4]), int(s[4:6])
		yyyy = 2000 + yy if yy <= 24 else 1900 + yy
		try:
			return date(yyyy, mm, dd)
		except Exception:
			return None
	return None


def mask_phi_value(value: object) -> str:
	s = str(value)
	if not s:
		return ""
	if len(s) <= 2:
		return "*"
	return s[0] + "*" * max(1, len(s) - 2) + s[-1]


def mask_phi_dataframe(df: pd.DataFrame) -> pd.DataFrame:
	masked = df.copy()
	# Drop identifiers entirely
	masked = masked.drop(columns=["patient_id", "id"], errors="ignore")
	phi_like_cols = [
		c for c in masked.columns
		if any(k in c.lower() for k in ["name", "phone", "email", "address", "dob", "ssn"])
	]
	for c in phi_like_cols:
		masked[c] = masked[c].astype(str).map(mask_phi_value)
	return masked


def summarize_patient_privately(df: pd.DataFrame, date_col_guess: Optional[str] = None, status_col_guess: Optional[str] = None) -> str:
	if df is None or len(df) == 0:
		return "No matching patient records were found."
	status_col = status_col_guess if status_col_guess in df.columns else (
		"pickup_status" if "pickup_status" in df.columns else None
	)
	date_col = date_col_guess if date_col_guess in df.columns else None
	if date_col is None:
		for c in df.columns:
			if "date" in c.lower() or "time" in c.lower():
				date_col = c
				break

	total = int(len(df))
	pending = 0
	completed = 0
	if status_col:
		lower = df[status_col].astype(str).str.lower()
		completed = int(lower.isin(["picked up", "picked_up", "complete", "completed"]).sum())
		pending = max(0, total - completed)

	last_year_text = "unknown"
	if date_col is not None:
		try:
			dates = pd.to_datetime(df[date_col], errors="coerce").dropna()
			if len(dates) > 0:
				last_year_text = str(int(dates.max().year))
		except Exception:
			pass

	return (
		f"Verified patient context (de-identified): total transactions={total}, completed={completed}, "
		f"pending={pending}, most recent activity year={last_year_text}."
	)


def answer_local_patient_question(question: str, df: pd.DataFrame) -> str:
	q = (question or "").lower()
	base = summarize_patient_privately(df)
	if "pending" in q or "ready" in q:
		status_col = "pickup_status" if "pickup_status" in df.columns else None
		pending = 0
		if status_col:
			lower = df[status_col].astype(str).str.lower()
			pending = int((~lower.isin(["picked up", "picked_up", "complete", "completed"])) .sum())
		return base + f" Based on current records, estimated pending items={pending}."
	if "last" in q and ("pickup" in q or "activity" in q):
		date_col = None
		for c in df.columns:
			if "date" in c.lower() or "time" in c.lower():
				date_col = c
				break
		if date_col is not None:
			try:
				d = pd.to_datetime(df[date_col], errors="coerce").dropna()
				if len(d) > 0:
					return base + " Most recent activity occurred in year=" + str(int(d.max().year)) + "."
			except Exception:
				pass
	return base


def _find_status_column(df: pd.DataFrame) -> Optional[str]:
	for col in df.columns:
		low = col.lower()
		if any(k in low for k in ["pickup_status", "status", "ready"]):
			return col
	return None


def _find_price_column(df: pd.DataFrame) -> Optional[str]:
	for key in ["price", "copay", "co_pay", "amount", "total", "cost"]:
		for col in df.columns:
			if key in col.lower():
				return col
	return None


def _to_number(value: object) -> float:
	s = str(value).strip()
	if not s:
		return 0.0
	# Remove common currency formatting
	for ch in ["$", ","]:
		s = s.replace(ch, "")
	try:
		return float(s)
	except Exception:
		return 0.0


def compute_ready_summary(df: pd.DataFrame) -> tuple[int, float]:
	"""Return (ready_count, total_cost) based on heuristics.

	- Detect status column; treat values containing 'ready' as ready for pickup
	- Detect a price-like column and sum across ready rows
	"""
	if df is None or len(df) == 0:
		return 0, 0.0
	status_col = _find_status_column(df)
	if status_col is None:
		return 0, 0.0
	status_series = df[status_col].astype(str).str.lower()
	ready_mask = status_series.str.contains("ready", na=False)
	ready_count = int(ready_mask.sum())
	if ready_count == 0:
		return 0, 0.0
	price_col = _find_price_column(df)
	if price_col is None:
		return ready_count, 0.0
	ready_prices = df.loc[ready_mask, price_col].map(_to_number)
	return ready_count, float(ready_prices.sum())


