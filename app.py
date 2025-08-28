import os
from typing import Optional

import streamlit as st

# Import functions directly from the modules
try:
    from src.data import load_data_from_upload, load_data_from_path, get_sample_data, show_data_tab
    from src.dashboard import show_dashboard_tab
    from src.training import show_training_tab
    from src.assistant import show_assistant_tab
    from src.ipad_connection import show_ipad_connection_tab
except ImportError as e:
    st.error(f"Import error: {e}")
    st.info("Please check that all required modules are available")
    st.stop()


def initialize_session_state() -> None:
	if "transactions_df" not in st.session_state:
		st.session_state["transactions_df"] = None
	if "openai_model" not in st.session_state:
		st.session_state["openai_model"] = os.getenv("OPENAI_MODEL", "gpt-4o-mini")


def main() -> None:
	try:
		st.set_page_config(
			page_title="Pharmacy Pickup Assistant",
			page_icon="💊",
			layout="wide",
		)
	except TypeError:
		# Fallback for environments where certain arguments are unsupported
		try:
			st.set_page_config(layout="wide")
		except Exception:
			pass
	initialize_session_state()

	# Custom dark theme CSS
	st.markdown("""
	<style>
	.main .block-container {
		padding-top: 2rem;
		padding-bottom: 2rem;
	}
	
	.stApp {
		background-color: #000000;
		color: #FFB6C1;
	}
	
	.stSidebar {
		background-color: #1A1A1A;
	}
	
	.stSelectbox > div > div {
		background-color: #1A1A1A;
		color: #FFB6C1;
	}
	
	.stTextInput > div > div > input {
		background-color: #1A1A1A;
		color: #FFB6C1;
		border-color: #FF6B6B;
	}
	
	.stButton > button {
		background-color: #FF6B6B;
		color: #000000;
		border: none;
	}
	
	.stButton > button:hover {
		background-color: #FF8E8E;
		color: #000000;
	}
	
	.stSuccess {
		background-color: #1A1A1A;
		border-color: #FF6B6B;
		color: #FFB6C1;
	}
	
	.stInfo {
		background-color: #1A1A1A;
		border-color: #FF6B6B;
		color: #FFB6C1;
	}
	
	.stError {
		background-color: #1A1A1A;
		border-color: #FF6B6B;
		color: #FFB6C1;
	}
	
	.stWarning {
		background-color: #1A1A1A;
		border-color: #FF6B6B;
		color: #FFB6C1;
	}
	
	.stDataFrame {
		background-color: #1A1A1A;
		color: #FFB6C1;
	}
	
	.stTabs [data-baseweb="tab-list"] {
		background-color: #1A1A1A;
	}
	
	.stTabs [data-baseweb="tab"] {
		background-color: #1A1A1A;
		color: #FFB6C1;
	}
	
	.stTabs [aria-selected="true"] {
		background-color: #FF6B6B;
		color: #000000;
	}
	</style>
	""", unsafe_allow_html=True)

	st.title("💊 Pharmacy Pickup Dashboard & Assistant")
	st.caption("Visualize transactions, review training metrics, and chat with a domain-tuned assistant.")

	# Sidebar for data loading
	with st.sidebar:
		st.header("Data")
		
		# iPad Connection Status
		st.subheader("📱 iPad Status")
		
		if st.session_state.get("ipad_connected", False):
			st.success("✅ Connected")
			st.caption(f"ID: {st.session_state.get('ipad_device_id', 'Unknown')}")
		else:
			st.error("❌ Not Connected")
			st.caption("Go to iPad Connection tab to connect")
		
		st.divider()
		
		# Data loading options
		st.subheader("📁 Load Data")
		uploaded_file = st.file_uploader(
			"Upload transactions CSV",
			type=["csv"],
			help="Columns like date, status, patient_id, transaction_id, wait_minutes are helpful but optional.",
		)
		use_sample = st.checkbox("Use sample dataset", value=True)
		st.caption("Or load from a folder/path below:")
		path_input = st.text_input("Path or folder (optional)", value="MockData")
		if st.button("Load Data", use_container_width=True):
			if uploaded_file is not None:
				st.session_state["transactions_df"] = load_data_from_upload(uploaded_file)
				st.success("Uploaded data loaded.")
			elif path_input:
				try:
					st.session_state["transactions_df"] = load_data_from_path(path_input)
					st.success(f"Loaded data from {path_input}.")
				except Exception as e:
					st.error(f"Failed to load from path: {e}")
			elif use_sample:
				st.session_state["transactions_df"] = get_sample_data()
				st.success("Sample data loaded.")
			else:
				st.warning("Please upload a CSV or select sample data.")
		
		# Show current data info
		if "transactions_df" in st.session_state and st.session_state["transactions_df"] is not None:
			df = st.session_state["transactions_df"]
			st.markdown("**📊 Current Data:**")
			st.info(f"• **Rows:** {len(df):,}")
			st.info(f"• **Columns:** {len(df.columns)}")
			st.info(f"• **File:** {getattr(df, 'name', 'Unknown')}")
			
			# Option to clear data
			if st.button("🗑️ Clear Data"):
				del st.session_state["transactions_df"]
				st.rerun()
		

		
		st.divider()
		
		openai_key_from_env = bool(os.getenv("OPENAI_API_KEY"))
		st.divider()
		st.subheader("OpenAI Settings")
		st.write("API key is read from environment variable OPENAI_API_KEY or Streamlit secrets.")
		if openai_key_from_env:
			st.caption("OPENAI_API_KEY detected in environment.")
		else:
			st.caption("No OPENAI_API_KEY detected in environment. You can add it to .streamlit/secrets.toml.")
		st.session_state["openai_model"] = st.text_input(
			"Model",
			value=st.session_state["openai_model"],
			help="e.g., gpt-4o-mini, gpt-4o, o3-mini for reasoning, etc.",
		)

	# Create tabs for different sections
	tab1, tab2, tab3, tab4, tab5 = st.tabs([
		"Data", "Dashboard", "Training", "Assistant", "iPad Connection"
	])
	
	with tab1:
		st.subheader("Data Preview")
		df = st.session_state.get("transactions_df")
		if df is None:
			st.info("Load data from the sidebar to begin.")
		else:
			st.dataframe(df.head(200), use_container_width=True)
			st.caption(f"Rows: {len(df):,} | Columns: {len(df.columns):,}")

	with tab2:
		show_dashboard_tab(st.session_state.get("transactions_df"))

	with tab3:
		show_training_tab()

	with tab4:
		show_assistant_tab()

	with tab5:
		show_ipad_connection_tab()


if __name__ == "__main__":
	main()