import streamlit as st
import pandas as pd
import time
import db_manager
import hardware_bridge
import logger
import auth

# Page Config
st.set_page_config(page_title="Fault Detection Overview", layout="wide")

# Initialize DB
db_manager.init_db()

# Start Hardware Bridge
if 'bridge_started' not in st.session_state:
    hardware_bridge.start_background_thread()
    st.session_state['bridge_started'] = True

# Authentication
if not auth.check_password():
    st.stop()

# Get User Role
username, role = auth.get_current_user()

# --- Sidebar Navigation ---
st.sidebar.title(f"User: {username} ({role})")

if st.sidebar.button("Logout"):
    auth.logout()

st.sidebar.title("Navigation")

# Define available pages based on role
if role == "admin":
    options = ["Dashboard (News)", "Approvals", "Folder Navigation", "Assignments", "Database", "History"]
else:
    options = ["Dashboard (News)", "My Tasks"]

page = st.sidebar.radio("Go to", options)

import os

# Create images directory if not exists
if not os.path.exists("captured_images"):
    os.makedirs("captured_images")

# --- Helper Functions ---
def display_pole_card(pole, allow_assign=False, allow_rectify=False):
    """Displays a single pole card."""
    # Convert Row to dict to ensure .get() works
    pole = dict(pole)
    status_color = "red" if pole['status'] == 'Red' else "green"
    
    with st.container(border=True):
        col1, col2 = st.columns([3, 1])
        with col1:
            st.markdown(f"### {pole['pole_id']}")
            st.markdown(f"**Region:** {pole['region']} | **Zone:** {pole['area']} | **Street:** {pole.get('street', 'N/A')}")
            st.markdown(f"Status: <strong style='color: {status_color}'>{pole['status']}</strong>", unsafe_allow_html=True)
            st.markdown(f"Voltage: `{pole['voltage']:.1f} V` | Current: `{pole['current']:.1f} A`")
            if pole['assigned_to']:
                 st.markdown(f"👷 Assigned to: **{pole['assigned_to']}**")
            
            # Show Verification Status
            v_status = pole.get('verification_status', 'None')
            if v_status == 'Pending':
                 st.info("⏳ Pending Admin Approval")
        
        with col2:
            maps_url = f"https://www.google.com/maps/search/?api=1&query={pole['lat']},{pole['lon']}"
            st.link_button("📍 Location", maps_url, use_container_width=True)

        # Action Buttons
        if allow_assign and pole['status'] == 'Red':
             lineman = st.selectbox(f"Assign ({pole['pole_id']})", ["lineman_a", "lineman_b", "lineman_c"], key=f"assign_{pole['id']}")
             if st.button(f"Assign Task", key=f"btn_assign_{pole['id']}", use_container_width=True):
                 db_manager.assign_pole(pole['pole_id'], lineman)
                 logger.log_event(pole['pole_id'], "ASSIGNMENT", f"Assigned to {lineman} by {username}")
                 st.success(f"Assigned to {lineman}")
                 time.sleep(1)
                 st.rerun()

        if allow_rectify and pole['status'] == 'Red':
             # Check if already pending
             if pole.get('verification_status') == 'Pending':
                 st.warning("Proof submitted. Waiting for approval.")
             else:
                 st.markdown("---")
                 uploaded_file = st.file_uploader(f"Upload Proof ({pole['pole_id']})", type=['png', 'jpg', 'jpeg'], key=f"file_{pole['id']}")
                 
                 if uploaded_file is not None:
                     if st.button(f"Submit for Verification", key=f"btn_verify_{pole['id']}", type="primary", use_container_width=True):
                         # Save File
                         file_path = os.path.join("captured_images", f"{pole['pole_id']}_{int(time.time())}.png")
                         with open(file_path, "wb") as f:
                             f.write(uploaded_file.getbuffer())
                         
                         db_manager.submit_proof(pole['pole_id'], file_path)
                         logger.log_event(pole['pole_id'], "PROOF_SUBMITTED", f"Proof uploaded by {username}")
                         st.success("Proof submitted! Status: Pending Approval")
                         time.sleep(1)
                         st.rerun()

# --- Page: Dashboard (News) ---
if page == "Dashboard (News)":
    st.title("📢 Live Updates & News")
    
    if st.button("Refresh Feed"):
        st.rerun()
        
    # Section 1: Active Critical Alerts Summary
    st.subheader("🔥 Active Critical Output")
    red_poles = db_manager.get_poles_by_status('Red')
    if not red_poles:
        st.success("✅ All Systems Normal. No active faults.")
    else:
        for pole in red_poles:
            pole = dict(pole) # Convert Row to dict
            status_msg = f"⚠️ **{pole['pole_id']}** in **{pole['region']}** is FAULTED!"
            if pole.get('verification_status') == 'Pending':
                status_msg += " (⏳ Pending Verification)"
            elif pole['assigned_to']:
                status_msg += f" (👷 Assigned to {pole['assigned_to']})"
            else:
                status_msg += " (Unassigned)"
            st.error(status_msg)

    # Section 2: Recent Activity Log
    st.subheader("📜 Recent Activity Feed")
    try:
        df = pd.read_csv("fault_history.csv")
        # Show last 10 events, newest first
        latest_events = df.tail(10).iloc[::-1]
        
        for index, row in latest_events.iterrows():
            icon = "🔧" if row['Event'] == 'RECTIFIED' else "🚨" if row['Event'] == 'FAULT' else "📸" if row['Event'] == 'PROOF_SUBMITTED' else "👷"
            st.markdown(f"**{row['Timestamp']}** {icon} **{row['PoleID']}**: {row['Event']} - {row['Description']}")
            
    except Exception:
        st.info("No activity logs available yet.")

# --- Page: Approvals (Admin Only) ---
elif page == "Approvals":
    st.title("✅ Verification & Approvals")
    st.markdown("Review proof of work submitted by linemen.")
    
    pending_poles = db_manager.get_pending_approvals()
    
    if not pending_poles:
        st.success("No pending approvals.")
    else:
        for pole in pending_poles:
            pole = dict(pole) # Convert Row to dict
            with st.container(border=True):
                col1, col2 = st.columns([1, 1])
                with col1:
                    st.subheader(f"{pole['pole_id']}")
                    st.write(f"**Lineman:** {pole['assigned_to']}")
                    st.write(f"**Location:** {pole['region']} > {pole['area']}")
                    
                    if st.button(f"✅ Approve & Clear Fault", key=f"btn_approve_{pole['id']}", type="primary"):
                        db_manager.approve_rectification(pole['pole_id'])
                        logger.log_event(pole['pole_id'], "RECTIFIED", f"Approved by {username}")
                        st.balloons()
                        time.sleep(1)
                        st.rerun()
                        
                with col2:
                    if pole['proof_image'] and os.path.exists(pole['proof_image']):
                        st.image(pole['proof_image'], caption="Uploaded Proof", width=300)
                    else:
                        st.write("❌ Image not found or corrupted.")

# --- Page: Assignments (Admin Only) ---
elif page == "Assignments":
    st.title("📋 Fault Assignments")
    st.markdown("Assign unaddressed faults to linemen.")
    
    if st.button("Refresh List"):
        st.rerun()

    unassigned_poles = db_manager.get_unassigned_red_poles()
    
    if not unassigned_poles:
        st.info("No unassigned faults.")
    else:
        for pole in unassigned_poles:
            display_pole_card(pole, allow_assign=True)

# --- Page: My Tasks (Lineman Only) ---
elif page == "My Tasks":
    st.title(f"👷 Tasks for {username}")
    
    if st.button("Refresh Tasks"):
        st.rerun()

    my_poles = db_manager.get_assigned_poles(username)
    
    if not my_poles:
        st.success("🎉 You have no active tasks!")
    else:
         for pole in my_poles:
            display_pole_card(pole, allow_rectify=True)

# --- Page: Folder Navigation (Admin Only) ---
elif page == "Folder Navigation":
    # st.title("📂 Folder Navigation") # Removed header
    
    if 'folder_path' not in st.session_state:
        st.session_state['folder_path'] = []

    if st.session_state['folder_path']:
        if st.button("⬅️ Back"):
            st.session_state['folder_path'].pop()
            st.rerun()
        st.write(f"Current Path: **{' > '.join(st.session_state['folder_path'])}**")
    else:
        st.write("Current Path: **Home**")

    path_len = len(st.session_state['folder_path'])
    
    if path_len == 0:
        st.subheader("Select Region")
        regions = db_manager.get_unique_regions()
        # Vertical List (No Columns)
        for region in regions:
            with st.container(border=True):
                st.markdown(f"#### {region}")
                if st.button("Open >", key=f"btn_r_{region}", use_container_width=True):
                    st.session_state['folder_path'].append(region)
                    st.rerun()
                    
    elif path_len == 1:
        current_region = st.session_state['folder_path'][0]
        st.subheader(f"Region: {current_region} > Select Zone")
        zones = db_manager.get_zones_by_region(current_region)
        # Vertical List (No Columns)
        for zone in zones:
            with st.container(border=True):
                st.markdown(f"#### {zone}")
                if st.button("Open >", key=f"btn_z_{zone}", use_container_width=True):
                    st.session_state['folder_path'].append(zone)
                    st.rerun()
                    
    elif path_len == 2:
        # Level 2: Streets
        current_region = st.session_state['folder_path'][0]
        current_zone = st.session_state['folder_path'][1]
        st.subheader(f"{current_region} > {current_zone} > Select Street")
        
        streets = db_manager.get_streets_by_zone(current_region, current_zone)
        # Vertical List
        for street in streets:
            with st.container(border=True):
                st.markdown(f"#### {street}")
                if st.button("Open >", key=f"btn_s_{street}", use_container_width=True):
                    st.session_state['folder_path'].append(street)
                    st.rerun()

    elif path_len == 3:
        # Level 3: Poles
        current_region = st.session_state['folder_path'][0]
        current_zone = st.session_state['folder_path'][1]
        current_street = st.session_state['folder_path'][2]
        st.subheader(f"{current_region} > {current_zone} > {current_street} > Poles")
        
        poles = db_manager.get_poles_by_street(current_region, current_zone, current_street)
        poles_list = [dict(row) for row in poles]
        poles_list.sort(key=lambda x: (x['status'] != 'Red', x['pole_id']))
        
        if not poles_list:
            st.info("No poles found in this street.")
        else:
            for pole in poles_list:
                display_pole_card(pole, allow_assign=True, allow_rectify=True)

# --- Page: Database (Admin Only) ---
elif page == "Database":
    # st.title("💾 Raw Database View") # Removed header
    if st.button("Refresh DB"):
        st.rerun()
    poles = db_manager.get_all_poles()
    df = pd.DataFrame([dict(row) for row in poles])
    
    if not df.empty:
        # Check if assigned_to exists in DF, if not add it (handling migration lag)
        if 'assigned_to' not in df.columns:
            df['assigned_to'] = "N/A"
        df = df[['pole_id', 'region', 'area', 'status', 'assigned_to', 'verification_status', 'voltage', 'current', 'last_updated']]
    
    regions = db_manager.get_unique_regions()
    if regions:
        tabs = st.tabs(regions)
        for i, region in enumerate(regions):
            with tabs[i]:
                st.subheader(f"{region} Data")
                region_df = df[df['region'] == region]
                st.dataframe(region_df, use_container_width=True)
    else:
        st.info("No regions found in database.")

# --- Page: History (Admin Only) ---
elif page == "History":
    # st.title("📜 Fault History Log") # Removed header
    try:
        df_log = pd.read_csv("fault_history.csv")
        st.dataframe(df_log, use_container_width=True)
    except FileNotFoundError:
        st.warning("No history log found yet.")
