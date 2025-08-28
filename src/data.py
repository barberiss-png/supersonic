from __future__ import annotations

from io import BytesIO
from typing import Optional, List

import os
import glob
import pandas as pd


def load_data_from_upload(upload: BytesIO) -> pd.DataFrame:
	data = upload.read()
	df = pd.read_csv(BytesIO(data))
	return _postprocess_dataframe(df)


def get_sample_data() -> pd.DataFrame:
	return _postprocess_dataframe(pd.read_csv("mock_pharmacy_data.csv"))


def load_data_from_path(path: str) -> pd.DataFrame:
	"""Load a CSV from an absolute/relative file path or from the first CSV in a folder."""
	if not path:
		raise ValueError("Empty path provided")
	path = os.path.expanduser(path)
	path = os.path.expandvars(path)
	if os.path.isdir(path):
		candidates = _find_csvs_in_directory(path)
		if not candidates:
			raise FileNotFoundError(f"No CSV files found in folder: {path}")
		csv_path = candidates[0]
		return _postprocess_dataframe(_safe_read_csv(csv_path))
	if os.path.isfile(path):
		return _postprocess_dataframe(_safe_read_csv(path))
	raise FileNotFoundError(f"Path not found: {path}")


def _find_csvs_in_directory(directory_path: str) -> List[str]:
	pattern = os.path.join(directory_path, "*.csv")
	files = sorted(glob.glob(pattern))
	return files


def _safe_read_csv(path: str) -> pd.DataFrame:
	# Try UTF-8 first, then fallback to latin-1 for Windows CSVs
	try:
		return pd.read_csv(path)
	except UnicodeDecodeError:
		return pd.read_csv(path, encoding="latin-1")


def _postprocess_dataframe(df: pd.DataFrame) -> pd.DataFrame:
	# Simple column mapping for the actual data structure
	standardized = df.copy()
	
	# Map the actual column names to what the system expects
	column_mapping = {
		'first_name': 'first_name',
		'last_name': 'last_name', 
		'DOB': 'dob',
		'Address': 'address',
		'Phone Number': 'phone',
		'Medication': 'medication_name',
		'id': 'patient_id'
	}
	
	# Apply the mapping
	for old_name, new_name in column_mapping.items():
		if old_name in standardized.columns:
			standardized = standardized.rename(columns={old_name: new_name})
	
	# Create a combined name column if first_name and last_name exist
	if 'first_name' in standardized.columns and 'last_name' in standardized.columns:
		standardized['name'] = (
			standardized['first_name'].astype(str).str.strip() + ' ' + 
			standardized['last_name'].astype(str).str.strip()
		).str.strip()
	
	# Create missing required columns with default values
	if 'pickup_status' not in standardized.columns:
		standardized['pickup_status'] = 'ready_for_pickup'  # Default status
	
	if 'strength' not in standardized.columns:
		standardized['strength'] = 'Standard'  # Default strength
	
	if 'quantity' not in standardized.columns:
		standardized['quantity'] = 30  # Default quantity
	
	if 'refills_remaining' not in standardized.columns:
		standardized['refills_remaining'] = 2  # Default refills
	
	# Clean column names
	standardized.columns = _clean_and_deduplicate_columns(list(standardized.columns))
	
	# Parse dates
	candidate_date_cols = [
		c for c in df.columns if "date" in c.lower() or "time" in c.lower() or c.lower() == "dob"
	]
	for c in candidate_date_cols:
		try:
			standardized[c] = pd.to_datetime(standardized[c], errors="coerce")
		except Exception:
			pass

	return standardized


def _clean_and_deduplicate_columns(columns: List[str]) -> List[str]:
	"""Collapse whitespace and ensure non-unique names become unique with numeric suffixes.

	Example: ["Phone Number", "Phone  Number", "phone number"] ->
	["Phone Number", "Phone Number_2", "phone number_3"]
	"""
	seen_lower_to_count: dict[str, int] = {}
	result: List[str] = []
	for raw in columns:
		name = str(raw)
		# Collapse repeated whitespace and trim
		name = " ".join(name.split()).strip()
		if name == "":
			name = "unnamed"
		key = name.lower()
		count = seen_lower_to_count.get(key, 0) + 1
		seen_lower_to_count[key] = count
		if count == 1:
			result.append(name)
		else:
			result.append(f"{name}_{count}")
	return result


def show_data_tab():
    """Display the data management tab"""
    
    st.title("📊 Data Management")
    st.markdown("---")
    
    # Data loading options
    st.subheader("📁 Load Data")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📤 Upload File")
        uploaded_file = st.file_uploader(
            "Upload transactions CSV",
            type=["csv"],
            help="Columns like date, status, patient_id, transaction_id, wait_minutes are helpful but optional.",
        )
        
        if uploaded_file is not None:
            if st.button("📥 Load Uploaded Data", type="primary", use_container_width=True):
                try:
                    st.session_state["transactions_df"] = load_data_from_upload(uploaded_file)
                    st.success("✅ Uploaded data loaded successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Failed to load uploaded data: {e}")
    
    with col2:
        st.subheader("📂 Load from Path")
        path_input = st.text_input("Path or folder", value="MockData", help="Enter a file path or folder containing CSV files")
        
        if st.button("📂 Load from Path", type="primary", use_container_width=True):
            if path_input:
                try:
                    st.session_state["transactions_df"] = load_data_from_path(path_input)
                    st.success(f"✅ Data loaded from {path_input}!")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Failed to load from path: {e}")
            else:
                st.warning("Please enter a path")
    
    # Sample data option
    st.markdown("---")
    st.subheader("🎯 Sample Data")
    
    if st.button("📊 Load Sample Dataset", type="secondary", use_container_width=True):
        try:
            st.session_state["transactions_df"] = get_sample_data()
            st.success("✅ Sample data loaded successfully!")
            st.rerun()
        except Exception as e:
            st.error(f"❌ Failed to load sample data: {e}")
    
    # Current data display
    st.markdown("---")
    st.subheader("📈 Current Data")
    
    if "transactions_df" in st.session_state and st.session_state["transactions_df"] is not None:
        df = st.session_state["transactions_df"]
        
        # Data summary
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("📊 Rows", f"{len(df):,}")
        with col2:
            st.metric("📋 Columns", len(df.columns))
        with col3:
            st.metric("📁 Source", getattr(df, 'name', 'Unknown'))
        
        # Data preview
        st.subheader("👀 Data Preview")
        st.dataframe(df.head(10), use_container_width=True)
        
        # Column information
        st.subheader("📋 Column Details")
        col_info = pd.DataFrame({
            'Column': df.columns,
            'Type': df.dtypes.astype(str),
            'Non-Null Count': df.count(),
            'Sample Values': [str(df[col].dropna().head(3).tolist()) for col in df.columns]
        })
        st.dataframe(col_info, use_container_width=True)
        
        # Clear data option
        if st.button("🗑️ Clear Data", type="secondary"):
            del st.session_state["transactions_df"]
            st.success("✅ Data cleared!")
            st.rerun()
    
    else:
        st.info("📭 No data loaded yet. Use the options above to load your pharmacy transaction data.")
        st.markdown("""
        **💡 Tips for best results:**
        - Include columns like: `patient_id`, `name`, `dob`, `pickup_status`, `date`
        - CSV files work best
        - The system will automatically detect and standardize common column names
        """)


