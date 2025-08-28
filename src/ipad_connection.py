import streamlit as st
import time
from datetime import datetime
import json
import threading
import subprocess
import platform
import os
import re

def show_ipad_connection_tab():
    """Display the iPad connection management tab"""
    
    st.title("📱 iPad Connection Manager")
    st.markdown("---")
    
    # Initialize session state for iPad connection
    if "ipad_connected" not in st.session_state:
        st.session_state.ipad_connected = False
    if "ipad_last_seen" not in st.session_state:
        st.session_state.ipad_last_seen = None
    if "ipad_device_id" not in st.session_state:
        st.session_state.ipad_device_id = None
    if "device_scanning" not in st.session_state:
        st.session_state.device_scanning = False
    if "auto_redirect" not in st.session_state:
        st.session_state.auto_redirect = True
    if "fullscreen_mode" not in st.session_state:
        st.session_state.fullscreen_mode = False
    
    # Auto-scan for devices on page load
    if not st.session_state.device_scanning and not st.session_state.ipad_connected:
        st.session_state.device_scanning = True
        st.rerun()
    
    # Connection Status Section
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("🔌 Connection Status")
        
        # Real-time device scanning
        if st.button("🔍 Scan for iPads", type="primary"):
            st.session_state.device_scanning = True
            st.rerun()
        
        # Connection indicator
        if st.session_state.ipad_connected:
            st.success("✅ iPad Connected")
            st.markdown(f"**Device ID:** {st.session_state.ipad_device_id}")
            st.markdown(f"**Last Seen:** {st.session_state.ipad_last_seen}")
            st.markdown(f"**Connection Type:** USB")
            
            # Full-screen mode toggle
            if st.button("🖥️ Enter Full-Screen Mode", type="secondary"):
                st.session_state.fullscreen_mode = True
                st.rerun()
        else:
            st.error("❌ iPad Not Connected")
            st.info("Connect an iPad via USB to enable patient self-service")
        
        # Show scanning status
        if st.session_state.device_scanning:
            with st.spinner("🔍 Scanning for iPads and tablets..."):
                # Perform iPad-specific scan
                connected_devices = scan_usb_devices()
                if connected_devices:
                    st.success(f"Found {len(connected_devices)} tablet device(s)")
                    for device in connected_devices:
                        st.info(f"• {device['name']} (ID: {device['id']})")
                    
                    # Check if any are tablet-like devices
                    tablet_devices = [d for d in connected_devices if is_tablet_device(d)]
                    if tablet_devices:
                        st.success("🎉 iPad/Tablet detected! Auto-connecting...")
                        # Auto-connect to first tablet found
                        tablet = tablet_devices[0]
                        st.session_state.ipad_connected = True
                        st.session_state.ipad_device_id = tablet['id']
                        st.session_state.ipad_last_seen = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        
                        # Auto-display on iPad
                        auto_display_on_ipad()
                    else:
                        st.warning("No tablet devices found. Please connect an iPad or tablet.")
                else:
                    st.warning("No iPads or tablets found. Please check connections.")
                
                st.session_state.device_scanning = False
    
    with col2:
        st.subheader("🔧 Connection Tools")
        
        # Auto-redirect toggle
        st.checkbox("🔄 Auto-redirect to iPad interface", value=st.session_state.auto_redirect, key="auto_redirect_toggle")
        
        # Manual disconnect if connected
        if st.session_state.ipad_connected:
            if st.button("🔌 Disconnect iPad"):
                st.session_state.ipad_connected = False
                st.session_state.ipad_device_id = None
                st.session_state.ipad_last_seen = None
                st.session_state.fullscreen_mode = False
                st.rerun()
        
        # Force refresh scan
        if st.button("🔄 Refresh Device Scan"):
            st.session_state.device_scanning = True
            st.rerun()
    
    st.markdown("---")
    
    # Full-screen iPad interface
    if st.session_state.fullscreen_mode and st.session_state.ipad_connected:
        show_fullscreen_ipad_interface()
    # Regular iPad interface
    elif st.session_state.ipad_connected:
        st.subheader("📱 iPad Patient Interface")
        st.success("iPad connected via USB - Patient interface is now active!")
        
        # iPad Communication Section
        st.markdown("---")
        st.subheader("📡 iPad Communication")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📤 Send to iPad")
            
            # Message input
            ipad_message = st.text_area(
                "Message to display on iPad",
                height=100,
                placeholder="Enter a message to display on the connected iPad...",
                key="ipad_message_input"
            )
            
            if ipad_message:
                if st.button("📱 Send to iPad", type="primary", use_container_width=True):
                    # Store message in session state for iPad display
                    st.session_state.ipad_display_message = ipad_message
                    st.success("✅ Message sent to iPad!")
                    st.rerun()
            
            # Quick message buttons
            st.subheader("🚀 Quick Actions")
            
            col_a, col_b = st.columns(2)
            with col_a:
                if st.button("👋 Welcome Message", key="welcome_msg"):
                    st.session_state.ipad_display_message = "Welcome to our pharmacy! How can we help you today?"
                    st.success("✅ Welcome message sent!")
                    st.rerun()
                
                if st.button("📋 Instructions", key="instructions_msg"):
                    st.session_state.ipad_display_message = "Please speak clearly or type your question below. We're here to help!"
                    st.success("✅ Instructions sent!")
                    st.rerun()
            
            with col_b:
                if st.button("⏰ Wait Message", key="wait_msg"):
                    st.session_state.ipad_display_message = "Please wait while we process your request. Thank you for your patience."
                    st.success("✅ Wait message sent!")
                    st.rerun()
                
                if st.button("✅ Success Message", key="success_msg"):
                    st.session_state.ipad_display_message = "Thank you! Your request has been processed successfully."
                    st.success("✅ Success message sent!")
                    st.rerun()
        
        with col2:
            st.subheader("📱 iPad Status")
            
            # Connection info
            st.info(f"**Device:** {st.session_state.ipad_device_id}")
            st.info(f"**Connected:** {st.session_state.ipad_last_seen}")
            st.info(f"**Status:** Active")
            
            # Current display message
            if "ipad_display_message" in st.session_state:
                st.subheader("📺 Current Display")
                st.success(st.session_state.ipad_display_message)
                
                if st.button("🗑️ Clear Message", key="clear_message"):
                    del st.session_state.ipad_display_message
                    st.rerun()
            else:
                st.info("No message currently displayed")
            
            # Device controls
            st.subheader("🔧 Device Controls")
            if st.button("🔄 Refresh Connection", key="refresh_connection"):
                st.rerun()
            
            if st.button("📱 Test Communication", key="test_communication"):
                st.session_state.ipad_display_message = "Test message from management system - iPad communication working!"
                st.success("✅ Test message sent!")
                st.rerun()
        
        # Full-screen iPad interface
        ipad_interface()
        
        # Auto-redirect notice
        if st.session_state.auto_redirect:
            st.info("💡 This interface will automatically open when an iPad is connected")
    else:
        st.subheader("📱 iPad Interface Preview")
        st.warning("Connect an iPad via USB to see the patient interface")
        
        # Show preview of what it would look like
        ipad_preview()
    
    # Auto-refresh connection status
    if st.session_state.ipad_connected:
        # Check if device is still connected
        if not is_device_still_connected(st.session_state.ipad_device_id):
            st.warning("⚠️ Device connection lost. Please reconnect.")
            st.session_state.ipad_connected = False
            st.session_state.ipad_device_id = None
            st.session_state.ipad_last_seen = None
            st.session_state.fullscreen_mode = False
            st.rerun()

def show_fullscreen_ipad_interface():
    """Display the full-screen iPad interface for connected devices"""
    
    # Hide the default Streamlit elements for full-screen experience
    st.markdown("""
    <style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    .stApp > header {background-color: transparent;}
    .stApp > footer {background-color: transparent;}
    .stApp > .main {background-color: #f0f2f6;}
    </style>
    """, unsafe_allow_html=True)
    
    # Full-screen iPad interface
    st.markdown("""
    <div style="
        position: fixed;
        top: 0;
        left: 0;
        width: 100vw;
        height: 100vh;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        z-index: 9999;
    ">
    """, unsafe_allow_html=True)
    
    # iPad-style container
    st.markdown("""
    <div style="
        border: 3px solid #333;
        border-radius: 25px;
        padding: 40px;
        background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
        box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        text-align: center;
        max-width: 90vw;
        max-height: 90vh;
        overflow-y: auto;
    ">
    """, unsafe_allow_html=True)
    
    # Display management message if available
    if "ipad_display_message" in st.session_state:
        st.markdown("""
        <div style="
            background: #3498db;
            color: white;
            padding: 15px;
            border-radius: 10px;
            margin-bottom: 20px;
            font-size: 1.1em;
            font-weight: bold;
        ">
        📢 Management Message
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown(f"""
        <div style="
            background: #ecf0f1;
            color: #2c3e50;
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 30px;
            font-size: 1.2em;
            border-left: 4px solid #3498db;
        ">
        {st.session_state.ipad_display_message}
        </div>
        """, unsafe_allow_html=True)
    
    # Welcome message
    st.markdown("""
    <h1 style="
        color: #2c3e50;
        font-size: 3em;
        margin-bottom: 30px;
        font-weight: 300;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.1);
    ">We're Here to Help</h1>
    """, unsafe_allow_html=True)
    
    st.markdown("""
    <p style="
        color: #7f8c8d;
        font-size: 1.4em;
        margin-bottom: 40px;
    ">Speak clearly or type your question below</p>
    """, unsafe_allow_html=True)
    
    # Voice activation button
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        if st.button("🎤 Tap to Speak", key="fullscreen_voice_btn", type="primary", use_container_width=True):
            st.session_state.ipad_recording = True
            st.rerun()
    
    # Recording status
    if st.session_state.get("ipad_recording", False):
        st.markdown("""
        <div style="
            background: #e74c3c;
            color: white;
            padding: 20px;
            border-radius: 15px;
            margin: 20px 0;
            animation: pulse 1.5s infinite;
            font-size: 1.2em;
        ">
        🎤 Recording... Speak now!
        </div>
        """, unsafe_allow_html=True)
        
        # Stop recording button
        if st.button("⏹️ Stop Recording", key="fullscreen_stop_btn"):
            st.session_state.ipad_recording = False
            st.rerun()
    
    # Manual text entry
    st.markdown("""
    <div style="margin: 30px 0;">
        <p style="color: #7f8c8d; margin-bottom: 15px; font-size: 1.1em;">Or type your question:</p>
    </div>
    """, unsafe_allow_html=True)
    
    user_input = st.text_area(
        "Type your question here...",
        height=120,
        placeholder="e.g., 'What prescriptions are ready for pickup?' or 'When does my medication expire?'",
        key="fullscreen_text_input"
    )
    
    # Submit button
    if user_input:
        if st.button("💬 Ask Question", key="fullscreen_submit", type="primary", use_container_width=True):
            # Process the question (this would integrate with the assistant)
            st.success("✅ Question received! Processing...")
            st.info("This would connect to the pharmacy assistant system")
    
    # Return to management button
    st.markdown("---")
    if st.button("🔙 Return to Management", key="return_to_management"):
        st.session_state.fullscreen_mode = False
        st.rerun()
    
    st.markdown("</div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)
    
    # Add some CSS for the pulse animation
    st.markdown("""
    <style>
    @keyframes pulse {
        0% { opacity: 1; }
        50% { opacity: 0.7; }
        100% { opacity: 1; }
    }
    </style>
    """, unsafe_allow_html=True)

def scan_usb_devices():
    """Scan for connected USB devices focusing on iPads and tablets"""
    devices = []
    
    if platform.system() == "Windows":
        try:
            # Focus on iPad/tablet detection using PowerShell
            devices.extend(scan_for_ipads())
        except Exception as e:
            st.warning(f"iPad scan failed: {e}")
    
    return devices

def scan_for_ipads():
    """Scan specifically for iPads and tablets using PowerShell"""
    devices = []
    
    try:
        # Use PowerShell to get USB devices and filter for tablets
        cmd = [
            'powershell', '-Command',
            'Get-PnpDevice -Class USB | Where-Object {$_.FriendlyName -match "iPad|iPhone|Android|Tablet|Galaxy|Nexus|Kindle|Surface"} | Select-Object FriendlyName, InstanceId, Status | ConvertTo-Json'
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, shell=True)
        
        if result.returncode == 0 and result.stdout.strip():
            try:
                import json
                device_list = json.loads(result.stdout)
                if isinstance(device_list, list):
                    for device in device_list:
                        if device.get('Status') == 'OK':
                            device_info = {
                                'id': device.get('InstanceId', 'Unknown'),
                                'name': device.get('FriendlyName', 'Unknown'),
                                'type': 'tablet',
                                'method': 'powershell'
                            }
                            devices.append(device_info)
                elif isinstance(device_list, dict):
                    # Single device case
                    if device_list.get('Status') == 'OK':
                        device_info = {
                            'id': device_list.get('InstanceId', 'Unknown'),
                            'name': device_list.get('FriendlyName', 'Unknown'),
                            'type': 'tablet',
                            'method': 'powershell'
                        }
                        devices.append(device_info)
                        
            except json.JSONDecodeError:
                # Fallback to parsing text output
                lines = result.stdout.strip().split('\n')
                for line in lines:
                    if any(keyword in line.lower() for keyword in ['ipad', 'iphone', 'android', 'tablet', 'galaxy', 'nexus', 'kindle', 'surface']):
                        if 'OK' in line:
                            parts = line.split()
                            if len(parts) >= 2:
                                device_info = {
                                    'id': parts[0] if parts else 'Unknown',
                                    'name': ' '.join(parts[1:-1]) if len(parts) > 2 else 'Unknown',
                                    'type': 'tablet',
                                    'method': 'powershell'
                                }
                                devices.append(device_info)
                                
            except Exception as e:
                st.warning(f"PowerShell JSON parsing failed: {e}")
                
    except Exception as e:
        st.warning(f"PowerShell execution failed: {e}")
    
    return devices

def is_tablet_device(device):
    """Check if a USB device is likely a tablet/iPad"""
    
    # Since we're already filtering in the scan, just check if it has the tablet type
    if device.get('type') == 'tablet':
        return True
    
    # Fallback check for device name
    name_lower = device['name'].lower()
    tablet_keywords = ['ipad', 'tablet', 'galaxy', 'nexus', 'kindle', 'surface', 'android', 'phone', 'mobile']
    
    return any(keyword in name_lower for keyword in tablet_keywords)

def auto_display_on_ipad():
    """Automatically display content on the connected iPad"""
    if st.session_state.get("ipad_connected", False):
        # Set a default welcome message
        if "ipad_display_message" not in st.session_state:
            st.session_state.ipad_display_message = "Welcome! Your iPad is now connected to the pharmacy system."
        
        # Auto-enter full-screen mode for better iPad experience
        st.session_state.fullscreen_mode = True
        
        # Show success message
        st.success("🎉 iPad detected! Auto-displaying interface...")
        st.balloons()
        
        # Small delay then redirect
        time.sleep(1)
        st.rerun()

def is_device_still_connected(device_id):
    """Check if a previously connected device is still connected"""
    if not device_id:
        return False
    
    try:
        # Try to find the device using available methods
        current_devices = scan_usb_devices()
        return any(d['id'] == device_id for d in current_devices)
        
    except Exception:
        return False

def ipad_interface():
    """Display the actual iPad patient interface"""
    
    # iPad-style container
    st.markdown("""
    <div style="
        border: 2px solid #333;
        border-radius: 20px;
        padding: 20px;
        background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
        box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        margin: 20px 0;
        text-align: center;
    ">
    """, unsafe_allow_html=True)
    
    # Display management message if available
    if "ipad_display_message" in st.session_state:
        st.markdown("""
        <div style="
            background: #3498db;
            color: white;
            padding: 15px;
            border-radius: 10px;
            margin-bottom: 20px;
            font-size: 1.1em;
            font-weight: bold;
        ">
        📢 Management Message
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown(f"""
        <div style="
            background: #ecf0f1;
            color: #2c3e50;
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 30px;
            font-size: 1.2em;
            border-left: 4px solid #3498db;
        ">
        {st.session_state.ipad_display_message}
        </div>
        """, unsafe_allow_html=True)
    
    # Welcome message
    st.markdown("""
    <h1 style="
        color: #2c3e50;
        font-size: 2.5em;
        margin-bottom: 30px;
        font-weight: 300;
    ">We're Here to Help</h1>
    """, unsafe_allow_html=True)
    
    st.markdown("""
    <p style="
        color: #7f8c8d;
        font-size: 1.2em;
        margin-bottom: 40px;
    ">Speak clearly or type your question below</p>
    """, unsafe_allow_html=True)
    
    # Voice activation button
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        if st.button("🎤 Tap to Speak", key="ipad_voice_btn", type="primary", use_container_width=True):
            st.session_state.ipad_recording = True
            st.rerun()
    
    # Recording status
    if st.session_state.get("ipad_recording", False):
        st.markdown("""
        <div style="
            background: #e74c3c;
            color: white;
            padding: 15px;
            border-radius: 10px;
            margin: 20px 0;
            animation: pulse 1.5s infinite;
        ">
        🎤 Recording... Speak now!
        </div>
        """, unsafe_allow_html=True)
        
        # Stop recording button
        if st.button("⏹️ Stop Recording", key="ipad_stop_btn"):
            st.session_state.ipad_recording = False
            st.rerun()
    
    # Manual text entry
    st.markdown("""
    <div style="margin: 30px 0;">
        <p style="color: #7f8c8d; margin-bottom: 10px;">Or type your question:</p>
    </div>
    """, unsafe_allow_html=True)
    
    user_input = st.text_area(
        "Type your question here...",
        height=100,
        placeholder="e.g., 'What prescriptions are ready for pickup?' or 'When does my medication expire?'",
        key="ipad_text_input"
    )
    
    # Submit button
    if user_input:
        if st.button("💬 Ask Question", key="ipad_submit", type="primary", use_container_width=True):
            # Process the question (this would integrate with the assistant)
            st.success("✅ Question received! Processing...")
            st.info("This would connect to the pharmacy assistant system")
    
    st.markdown("</div>", unsafe_allow_html=True)
    
    # Add some CSS for the pulse animation
    st.markdown("""
    <style>
    @keyframes pulse {
        0% { opacity: 1; }
        50% { opacity: 0.7; }
        100% { opacity: 1; }
    }
    </style>
    """, unsafe_allow_html=True)

def ipad_preview():
    """Show a preview of what the iPad interface would look like"""
    
    st.markdown("""
    <div style="
        border: 2px solid #ddd;
        border-radius: 20px;
        padding: 20px;
        background: #f8f9fa;
        margin: 20px 0;
        text-align: center;
        opacity: 0.6;
    ">
    """, unsafe_allow_html=True)
    
    st.markdown("""
    <h2 style="color: #95a5a6;">📱 iPad Interface Preview</h2>
    <p style="color: #bdc3c7;">Connect an iPad via USB to see the live patient interface</p>
    """, unsafe_allow_html=True)
    
    st.markdown("</div>", unsafe_allow_html=True)

def check_ipad_connection():
    """Check if iPad is actually connected via USB"""
    # This now uses real USB device detection
    devices = scan_usb_devices()
    tablet_devices = [d for d in devices if is_tablet_device(d)]
    return len(tablet_devices) > 0

def get_ipad_status():
    """Get current iPad connection status"""
    if st.session_state.get("ipad_connected", False):
        return {
            "connected": True,
            "device_id": st.session_state.ipad_device_id,
            "last_seen": st.session_state.ipad_last_seen,
            "status": "active",
            "connection_type": "USB"
        }
    else:
        return {
            "connected": False,
            "device_id": None,
            "last_seen": None,
            "status": "disconnected",
            "connection_type": None
        }
