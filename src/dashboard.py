from __future__ import annotations

from typing import Optional

import pandas as pd
import plotly.express as px
import streamlit as st


def show_dashboard_tab(df: Optional[pd.DataFrame]) -> None:
	st.subheader("Dashboard")
	if df is None or len(df) == 0:
		st.info("Load data to see visualizations.")
		return

	with st.expander("Configuration", expanded=True):
		date_col = st.selectbox(
			"Date/Time column",
			options=[c for c in df.columns if str(df[c].dtype).startswith("datetime") or "date" in c.lower() or "time" in c.lower()],
			index=0 if len(df.columns) > 0 else None,
		)
		status_candidates = [
			c for c in df.columns if any(k in c.lower() for k in ["status", "pickup", "ready"])
		]
		if status_candidates:
			status_col = st.selectbox("Status column", options=status_candidates)
			pickup_values = st.multiselect(
				"Values considered 'picked up'",
				options=sorted(df[status_col].dropna().astype(str).unique()) if status_col in df.columns else [],
				default=[v for v in ["picked up", "picked_up", "complete", "completed"] if v in set(df[status_col].astype(str).str.lower())] if status_col in df.columns else [],
				help="Used to compute pickup rate.",
			)
		else:
			status_col = None
			pickup_values = []
			st.caption("No status-like column found; pickup KPIs will be limited.")

	metrics = _compute_metrics(df, date_col=date_col, status_col=status_col, pickup_values=pickup_values)
	col1, col2, col3 = st.columns(3)
	col1.metric("Total transactions", f"{metrics['total_tx']:,}")
	col2.metric("Unique patients", f"{metrics['unique_patients']:,}")
	col3.metric("Pickup rate", f"{metrics['pickup_rate']:.1f}%")

	if date_col:
		by_day = (
			df.dropna(subset=[date_col])
			.assign(date=lambda d: pd.to_datetime(d[date_col]).dt.date)
			.groupby("date")
			.size()
			.reset_index(name="transactions")
		)
		fig = px.line(by_day, x="date", y="transactions", title="Transactions over time")
		st.plotly_chart(fig, use_container_width=True)

	if status_col and status_col in df.columns:
		vc = df[status_col].astype(str).str.lower().value_counts()
		status_counts = vc.reset_index()
		status_counts.columns = [status_col, "count"]
		fig2 = px.bar(status_counts, x=status_col, y="count", title="Status distribution")
		st.plotly_chart(fig2, use_container_width=True)


def _compute_metrics(
	df: pd.DataFrame,
	date_col: Optional[str],
	status_col: Optional[str],
	pickup_values: list[str],
) -> dict:
	metrics = {
		"total_tx": int(len(df)),
		"unique_patients": int(df["patient_id"].nunique()) if "patient_id" in df.columns else 0,
		"pickup_rate": 0.0,
	}
	if status_col and status_col in df.columns and pickup_values:
		status_series = df[status_col].astype(str).str.lower()
		picked = status_series.isin([v.lower() for v in pickup_values]).sum()
		metrics["pickup_rate"] = 100.0 * picked / max(1, len(df))
	return metrics


