from __future__ import annotations

import os
from typing import List, Dict, Optional

import streamlit as st
import pandas as pd

try:
	from openai import OpenAI
except Exception:  # pragma: no cover
	OpenAI = None  # type: ignore

from src.hipaa import (
	verify_patient_by_criteria,
	mask_phi_dataframe,
	append_audit_log,
	answer_local_patient_question,
	disambiguate_by_contact,
	compute_ready_summary,
	get_patient_prescriptions_by_name,
)

SYSTEM_PROMPT = (
	"You are a friendly pharmacy assistant helping patients with their prescriptions. "
	"Be conversational and helpful. You can help with: "
	"- Checking prescription status and pickup information "
	"- Explaining medication details and refill options "
	"- Answering questions about costs and insurance "
	"- Providing general pharmacy guidance "
	"Always be patient, clear, and never reveal patient IDs or record identifiers."
)


def _get_client():
	# Use environment variable only to avoid secrets file requirement
	api_key = os.getenv("OPENAI_API_KEY")
	if not api_key or OpenAI is None:
		return None
	return OpenAI(api_key=api_key)


def show_assistant_tab() -> None:
	st.subheader("Assistant")
	st.caption("Chat with a GPT assistant tuned for pharmacy pickup workflows.")

	# Check if data is loaded
	df = st.session_state.get("transactions_df")
	if df is None:
		st.error("❌ **No data loaded!** Please load data from the sidebar first.")
		st.info("💡 **To fix this:** Go to the sidebar and click 'Load Data' with the checkbox 'Use sample dataset' selected.")
		
		# Auto-load sample data button for convenience
		if st.button("🚀 **Auto-load Sample Data**", type="primary", use_container_width=True):
			from src.data import get_sample_data
			st.session_state["transactions_df"] = get_sample_data()
			st.success("✅ Sample data loaded automatically!")
			st.rerun()
		return

	# Show data status
	st.success(f"✅ **Data loaded:** {len(df)} rows, {len(df.columns)} columns")
	
	st.markdown("**Patient verification (local; PHI stays on device):**")
	
	# Manual verification form
	with st.form("patient_verify", clear_on_submit=False):
		col_a, col_b = st.columns(2)
		with col_a:
			full_name = st.text_input("Full name (required)", key="verify_full_name", value="John Smith")
		with col_b:
			dob = st.text_input("DOB (MMDDYYYY or MMDDYY, required)", key="verify_dob", value="03151985")
		col_d, col_e = st.columns(2)
		with col_d:
			phone_hint = st.text_input("Phone (last 4 ok, optional)", key="verify_phone_hint")
		with col_e:
			address_hint = st.text_input("Address keyword (optional)", key="verify_address_hint")
		submitted = st.form_submit_button("🔐 Verify Patient", type="primary", use_container_width=True)

	# Handle verification from manual input
	if submitted:
		df = st.session_state.get("transactions_df")
		if df is None:
			st.warning("Load transactions first (sidebar).")
			return
		
		verify_name = full_name
		verify_dob = dob
		
		# Require full name and DOB
		if not verify_name or not verify_dob:
			st.warning("Full name and DOB are required.")
			return
		
		criteria: Dict[str, str] = {}
		if "name" in df.columns:
			criteria["name"] = verify_name
		if "dob" in df.columns:
			criteria["dob"] = verify_dob
		
		# Step 1: Verify patient identity (returns unique patient profiles)
		matched = verify_patient_by_criteria(df, criteria)
		
		# Handle multiple matches with GPT disambiguation
		if len(matched) > 1:
			st.warning(f"⚠️ **Multiple patients found with similar name and DOB** ({len(matched)} matches)")
			
			# Show matched patients (masked for privacy)
			st.markdown("**🔍 Similar patient profiles found:**")
			matched_display = mask_phi_dataframe(matched[["name", "dob"]].head(3))
			st.dataframe(matched_display, use_container_width=True)
			
			# GPT disambiguation prompt
			st.markdown("""
			<div style="background-color: #fff3cd; padding: 15px; border-radius: 8px; border: 1px solid #ffc107; margin: 15px 0;">
				<h5 style="color: #856404; margin: 0 0 10px 0;">🤖 **AI Assistant Disambiguation**</h5>
				<p style="color: #856404; margin: 0 0 10px 0;">
					I found multiple patients with similar information. To help identify you correctly, please provide:
				</p>
				<ul style="color: #856404; margin: 0 0 10px 0; padding-left: 20px;">
					<li><strong>Last 4 digits of your phone number</strong>, or</li>
					<li><strong>Street name or city</strong> from your address</li>
				</ul>
			</div>
			""", unsafe_allow_html=True)
			
			# Disambiguation input
			disamb_col1, disamb_col2 = st.columns(2)
			with disamb_col1:
				phone_disamb = st.text_input("Last 4 digits of phone", key="phone_disamb", placeholder="e.g., 1234")
			with disamb_col2:
				address_disamb = st.text_input("Address keyword", key="address_disamb", placeholder="e.g., Main St")
			
			# Disambiguation button
			if st.button("🔍 **Confirm Identity**", type="primary", key="disamb_btn"):
				if phone_disamb or address_disamb:
					# Disambiguate using contact info
					matched = disambiguate_by_contact(matched, phone_hint=phone_disamb, address_hint=address_disamb)
					if len(matched) == 1:
						st.success("✅ **Identity confirmed!** Patient profile verified.")
					elif len(matched) > 1:
						st.error("❌ **Still multiple matches.** Please provide more specific information.")
						return
					else:
						st.error("❌ **No matches found.** Please check your information.")
						return
				else:
					st.warning("Please provide either phone or address information to confirm your identity.")
					return
		
		# Disambiguate further if multiple patients match and hints provided
		elif len(matched) > 1 and (phone_hint or address_hint):
			matched = disambiguate_by_contact(matched, phone_hint=phone_hint, address_hint=address_hint)

		append_audit_log("patient_verify", {"criteria_keys": list(criteria.keys()), "rows": int(len(matched))})

		if len(matched) == 0:
			st.session_state["verified_patient_profile"] = None
			st.session_state["verified_prescriptions"] = None
			st.info("No matching records found.")
		elif len(matched) > 1:
			st.session_state["verified_patient_profile"] = None
			st.session_state["verified_prescriptions"] = None
			st.warning("Still multiple patients. Provide more digits of phone or a more specific address keyword.")
			_display = matched.drop(columns=["patient_id"], errors="ignore")
			st.dataframe(mask_phi_dataframe(_display).head(50), use_container_width=True)
		else:
			# Single patient match - store the profile and prescriptions
			patient_profile = matched.iloc[0]
			st.session_state["verified_patient_profile"] = patient_profile
			
			# Get all prescriptions for this patient by patient ID
			patient_id = patient_profile["patient_id"]
			all_prescriptions = df[df["patient_id"] == patient_id].copy()
			st.session_state["verified_prescriptions"] = all_prescriptions
			
			# Show success message and patient profile immediately
			st.success(f"✅ **Patient Verified: {patient_profile['name']}**")
			
			# Create prominent patient profile section with visual cards
			st.markdown("---")
			st.markdown("""
			<div style="background: linear-gradient(135deg, #FF6B6B 0%, #FF8E8E 100%); padding: 20px; border-radius: 15px; margin: 20px 0; box-shadow: 0 4px 15px rgba(255, 107, 107, 0.3);">
				<h2 style="color: #000000; margin: 0; text-align: center; font-size: 24px; font-weight: bold;">🏥 PATIENT PROFILE</h2>
			</div>
			""", unsafe_allow_html=True)
			
			# Patient info cards in a row
			col1, col2, col3, col4 = st.columns(4)
			with col1:
				st.markdown("""
				<div style="background-color: #1A1A1A; padding: 15px; border-radius: 10px; text-align: center; border: 2px solid #FF6B6B;">
					<h4 style="color: #FFB6C1; margin: 0 0 5px 0;">👤 Patient Name</h4>
					<p style="color: #FFFFFF; margin: 0; font-size: 16px; font-weight: bold;">{}</p>
				</div>
				""".format(patient_profile["name"]), unsafe_allow_html=True)
			with col2:
				st.markdown("""
				<div style="background-color: #1A1A1A; padding: 15px; border-radius: 10px; text-align: center; border: 2px solid #FF6B6B;">
					<h4 style="color: #FFB6C1; margin: 0 0 5px 0;">📅 Date of Birth</h4>
					<p style="color: #FFFFFF; margin: 0; font-size: 16px; font-weight: bold;">{}</p>
				</div>
				""".format(patient_profile["dob"].strftime('%m/%d/%Y') if hasattr(patient_profile["dob"], 'strftime') else str(patient_profile["dob"])), unsafe_allow_html=True)
			with col3:
				st.markdown("""
				<div style="background-color: #1A1A1A; padding: 15px; border-radius: 10px; text-align: center; border: 2px solid #FF6B6B;">
					<h4 style="color: #FFB6C1; margin: 0 0 5px 0;">💊 Total Prescriptions</h4>
					<p style="color: #FFFFFF; margin: 0; font-size: 16px; font-weight: bold;">{}</p>
				</div>
				""".format(len(all_prescriptions)), unsafe_allow_html=True)
			with col4:
				st.markdown("""
				<div style="background-color: #1A1A1A; padding: 15px; border-radius: 10px; text-align: center; border: 2px solid #FF6B6B;">
					<h4 style="color: #FFB6C1; margin: 0 0 5px 0;">🆔 Patient ID</h4>
					<p style="color: #FFFFFF; margin: 0; font-size: 16px; font-weight: bold;">{}</p>
				</div>
				""".format(patient_profile["patient_id"]), unsafe_allow_html=True)
			
			# Prescription status overview with enhanced visuals
			st.markdown("""
			<div style="background: linear-gradient(135deg, #FFB6C1 0%, #FF8E8E 100%); padding: 20px; border-radius: 15px; margin: 20px 0; box-shadow: 0 4px 15px rgba(255, 182, 193, 0.3);">
				<h2 style="color: #000000; margin: 0; text-align: center; font-size: 24px; font-weight: bold;">📋 PRESCRIPTION STATUS OVERVIEW</h2>
			</div>
			""", unsafe_allow_html=True)
			
			# Count prescriptions by status
			status_counts = all_prescriptions["pickup_status"].value_counts()
			ready_count = status_counts.get("ready_for_pickup", 0)
			expired_count = status_counts.get("expired", 0)
			refillable_count = all_prescriptions[all_prescriptions["refills_remaining"] > 0]["refills_remaining"].sum()
			
			# Create enhanced status cards
			col1, col2, col3 = st.columns(3)
			with col1:
				st.markdown("""
				<div style="background-color: #1A1A1A; padding: 20px; border-radius: 15px; text-align: center; border: 3px solid #28a745; box-shadow: 0 4px 15px rgba(40, 167, 69, 0.3);">
					<h3 style="color: #28a745; margin: 0 0 10px 0; font-size: 18px;">✅ Ready for Pickup</h3>
					<p style="color: #FFFFFF; margin: 0; font-size: 32px; font-weight: bold;">{}</p>
					<p style="color: #FFB6C1; margin: 5px 0 0 0; font-size: 14px;">Available now</p>
				</div>
				""".format(ready_count), unsafe_allow_html=True)
			with col2:
				st.markdown("""
				<div style="background-color: #1A1A1A; padding: 20px; border-radius: 15px; text-align: center; border: 3px solid #dc3545; box-shadow: 0 4px 15px rgba(220, 53, 69, 0.3);">
					<h3 style="color: #dc3545; margin: 0 0 10px 0; font-size: 18px;">⚠️ Expired</h3>
					<p style="color: #FFFFFF; margin: 0; font-size: 32px; font-weight: bold;">{}</p>
					<p style="color: #FFB6C1; margin: 5px 0 0 0; font-size: 14px;">Contact pharmacy</p>
				</div>
				""".format(expired_count), unsafe_allow_html=True)
			with col3:
				st.markdown("""
				<div style="background-color: #1A1A1A; padding: 20px; border-radius: 15px; text-align: center; border: 3px solid #ffc107; box-shadow: 0 4px 15px rgba(255, 193, 7, 0.3);">
					<h3 style="color: #ffc107; margin: 0 0 10px 0; font-size: 18px;">🔄 Refills Available</h3>
					<p style="color: #FFFFFF; margin: 0; font-size: 32px; font-weight: bold;">{}</p>
					<p style="color: #FFB6C1; margin: 5px 0 0 0; font-size: 14px;">Can be refilled</p>
				</div>
				""".format(refillable_count), unsafe_allow_html=True)
			
			# Show detailed prescription information with enhanced header
			st.markdown("""
			<div style="background: linear-gradient(135deg, #FF6B6B 0%, #FFB6C1 100%); padding: 20px; border-radius: 15px; margin: 20px 0; box-shadow: 0 4px 15px rgba(255, 107, 107, 0.3);">
				<h2 style="color: #000000; margin: 0; text-align: center; font-size: 24px; font-weight: bold;">💊 PRESCRIPTION DETAILS BY STATUS</h2>
			</div>
			""", unsafe_allow_html=True)
			
			# Define refillable prescriptions first
			refillable_prescriptions = all_prescriptions[all_prescriptions["refills_remaining"] > 0]
			
			# Create horizontal columns for active prescriptions with visual distinction
			if ready_count > 0 or len(refillable_prescriptions) > 0:
				col1, col2 = st.columns(2)
				
				# Column 1: Ready for Pickup (Green theme)
				with col1:
					# Green header with background
					st.markdown(f"""
					<div style="background-color: #d4edda; padding: 15px; border-radius: 8px; border-left: 6px solid #28a745; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
						<h4 style="color: #155724; margin: 0; font-size: 18px;">Ready for Pickup</h4>
						<p style="color: #155724; margin: 8px 0 0 0; font-weight: bold; font-size: 16px;">{ready_count} prescriptions</p>
					</div>
					""", unsafe_allow_html=True)
					st.divider()
					
					if ready_count > 0:
						ready_prescriptions = all_prescriptions[all_prescriptions["pickup_status"] == "ready_for_pickup"]
						for _, rx in ready_prescriptions.iterrows():
							# Main drug information in prominent styling
							st.markdown(f"""
							<div style="background: linear-gradient(135deg, #1A1A1A 0%, #2A2A2A 100%); padding: 15px; border-radius: 10px; border: 2px solid #28a745; margin-bottom: 12px; box-shadow: 0 4px 10px rgba(40, 167, 69, 0.2);">
								<h4 style="color: #28a745; margin: 0; font-size: 20px; font-weight: bold;">{rx['medication_name']}</h4>
								<p style="color: #FFB6C1; margin: 8px 0 0 0; font-size: 16px; font-weight: 500;">{rx['strength']} • {rx['quantity']} available</p>
							</div>
							""", unsafe_allow_html=True)
							
							# Determine formulation from medication name
							formulation = "Tablet"
							if "inhaler" in rx['medication_name'].lower():
								formulation = "Inhaler"
							elif "suspension" in rx['medication_name'].lower():
								formulation = "Suspension"
							elif "cream" in rx['medication_name'].lower():
								formulation = "Cream"
							elif "ointment" in rx['medication_name'].lower():
								formulation = "Ointment"
							
							# Secondary information in consistent, smaller font
							st.markdown(f"""
							<div style="background-color: #1A1A1A; padding: 10px; border-radius: 8px; margin-bottom: 12px; border: 1px solid #FF6B6B;">
								<p style="color: #FFB6C1; margin: 0; font-size: 14px; line-height: 1.4;">
									<strong>Form:</strong> {formulation} • 
									<strong>Quantity:</strong> {rx['quantity']} • 
									<strong>Refills:</strong> {rx['refills_remaining']}
								</p>
							</div>
							""", unsafe_allow_html=True)
							st.divider()
				
				# Column 2: Refills Available (Yellow theme)
				with col2:
					# Yellow header with background
					refillable_count = len(refillable_prescriptions)
					st.markdown(f"""
					<div style="background-color: #fff3cd; padding: 15px; border-radius: 8px; border-left: 6px solid #ffc107; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
						<h4 style="color: #856404; margin: 0; font-size: 18px;">Refills Available</h4>
						<p style="color: #856404; margin: 8px 0 0 0; font-weight: bold; font-size: 16px;">{refillable_count} prescriptions</p>
					</div>
					""", unsafe_allow_html=True)
					st.divider()
					
					if refillable_count > 0:
						for _, rx in refillable_prescriptions.iterrows():
							# Main drug information in prominent styling
							st.markdown(f"""
							<div style="background: linear-gradient(135deg, #1A1A1A 0%, #2A2A2A 100%); padding: 15px; border-radius: 10px; border: 2px solid #ffc107; margin-bottom: 12px; box-shadow: 0 4px 10px rgba(255, 193, 7, 0.2);">
								<h4 style="color: #ffc107; margin: 0; font-size: 20px; font-weight: bold;">{rx['medication_name']}</h4>
								<p style="color: #FFB6C1; margin: 8px 0 0 0; font-size: 16px; font-weight: 500;">{rx['strength']} • {rx['quantity']} available</p>
							</div>
							""", unsafe_allow_html=True)
							
							# Determine formulation from medication name
							formulation = "Tablet"
							if "inhaler" in rx['medication_name'].lower():
								formulation = "Inhaler"
							elif "suspension" in rx['medication_name'].lower():
								formulation = "Suspension"
							elif "cream" in rx['medication_name'].lower():
								formulation = "Cream"
							elif "ointment" in rx['medication_name'].lower():
								formulation = "Ointment"
							
							# Secondary information in consistent, smaller font
							st.markdown(f"""
							<div style="background-color: #1A1A1A; padding: 10px; border-radius: 8px; margin-bottom: 12px; border: 1px solid #FF6B6B;">
								<p style="color: #FFB6C1; margin: 0; font-size: 14px; line-height: 1.4;">
									<strong>Form:</strong> {formulation} • 
									<strong>Quantity:</strong> {rx['quantity']} • 
									<strong>Refills:</strong> {rx['refills_remaining']}
								</p>
							</div>
							""", unsafe_allow_html=True)
							st.divider()
			
			# Expired prescriptions at bottom for reference only (Red theme with dropdown)
			if expired_count > 0:
				st.divider()
				# Red header with background
				st.markdown("""
				<div style="background-color: #f8d7da; padding: 15px; border-radius: 8px; border-left: 6px solid #dc3545; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
					<h4 style="color: #721c24; margin: 0; font-size: 18px;">Expired Prescriptions (Reference Only)</h4>
					<p style="color: #721c24; margin: 8px 0 0 0; font-size: 14px;">These medications are expired but may be requested for refills. Contact pharmacy staff.</p>
				</div>
				""", unsafe_allow_html=True)
				
				# Use expander for expired prescriptions
				with st.expander(f"View {expired_count} Expired Prescriptions", expanded=False):
					expired_prescriptions = all_prescriptions[all_prescriptions["pickup_status"] == "expired"]
					for _, rx in expired_prescriptions.iterrows():
						# Main drug information in prominent styling (red theme)
						st.markdown(f"""
						<div style="background: linear-gradient(135deg, #1A1A1A 0%, #2A2A2A 100%); padding: 15px; border-radius: 10px; border: 2px solid #dc3545; margin-bottom: 12px; box-shadow: 0 4px 10px rgba(220, 53, 69, 0.2);">
							<h4 style="color: #dc3545; margin: 0; font-size: 20px; font-weight: bold;">{rx['medication_name']}</h4>
							<p style="color: #FFB6C1; margin: 8px 0 0 0; font-size: 16px; font-weight: 500;">{rx['strength']} • {rx['quantity']} available</p>
						</div>
						""", unsafe_allow_html=True)
						
						# Determine formulation from medication name
						formulation = "Tablet"
						if "inhaler" in rx['medication_name'].lower():
							formulation = "Inhaler"
						elif "suspension" in rx['medication_name'].lower():
							formulation = "Suspension"
						elif "cream" in rx['medication_name'].lower():
							formulation = "Cream"
						elif "ointment" in rx['medication_name'].lower():
							formulation = "Ointment"
						
						# Secondary information in consistent, smaller font
						st.markdown(f"""
						<div style="padding: 8px 0; margin-bottom: 12px;">
							<p style="color: #666; margin: 0; font-size: 14px; line-height: 1.4;">
								<strong>Form:</strong> {formulation} • 
								<strong>Quantity:</strong> {rx['quantity']} • 
								<strong>Refills:</strong> {rx['refills_remaining']}
							</p>
						</div>
						""", unsafe_allow_html=True)
						st.divider()
			
			# All prescriptions summary table (collapsible)
			with st.expander("📊 **Complete Prescription Summary Table**", expanded=False):
				prescription_display = all_prescriptions.drop(columns=["patient_id"], errors="ignore").copy()
				prescription_display = mask_phi_dataframe(prescription_display)
				st.dataframe(prescription_display, use_container_width=True)
			
			# Auto-open patient profile after verification
			st.session_state["patient_profile_open"] = True
			
			# Show automatic ready prescription summary
			# Use the ready_count already calculated above for consistency
			if ready_count > 0:
				st.success(f"🎉 **You have {ready_count} prescriptions ready for pickup!**")
				st.info("💬 **What questions do you have about your medications?**")
			else:
				st.success("🎉 **Patient Profile Opened!** No prescriptions ready for pickup at this time.")
				st.info("💬 **What would you like to know about your prescriptions?**")
			








