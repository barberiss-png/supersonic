from __future__ import annotations

from io import BytesIO
from typing import Optional

import pandas as pd
import plotly.express as px
import streamlit as st


def _try_read_table(upload) -> Optional[pd.DataFrame]:
	name = getattr(upload, "name", "")
	if name.endswith(".csv"):
		return pd.read_csv(upload)
	if name.endswith(".json"):
		return pd.read_json(upload, lines=name.endswith(".jsonl"))
	return None


def show_training_tab() -> None:
	st.subheader("Training Metrics")
	st.caption("Upload training logs (CSV/JSON) to visualize loss, accuracy, etc.")

	upload = st.file_uploader("Upload metrics file (CSV/JSON)", type=["csv", "json", "jsonl"], key="training_upload")
	metric_x = st.text_input("Step/Time column", value="step")
	metric_y = st.text_input("Metric column", value="loss")

	if not upload:
		st.info("Upload a metrics file to visualize.")
		return

	try:
		df = _try_read_table(upload)
		if df is None:
			st.warning("Unsupported file format. Use CSV or JSON.")
			return
		st.dataframe(df.head(100), use_container_width=True)
		if metric_x in df.columns and metric_y in df.columns:
			fig = px.line(df, x=metric_x, y=metric_y, title=f"{metric_y} over {metric_x}")
			st.plotly_chart(fig, use_container_width=True)
		else:
			st.warning("Please provide valid column names for X and Y.")
	except Exception as e:  # pragma: no cover
		st.error(f"Failed to render metrics: {e}")






