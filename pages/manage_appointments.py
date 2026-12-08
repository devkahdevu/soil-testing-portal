"""
SoilCare Portal — Manage Appointments (Admin)
Allows administrators to search appointments, approve or reject requests,
update soil sample testing status, and publish notes for farmers.
"""

from __future__ import annotations

import html
import pandas as pd
import streamlit as st

import auth
import database as db
import ui_theme

admin = auth.require_admin()

ui_theme.render_page_header(
    title="Manage Soil Testing Appointments",
    subtitle="Search appointments by ID or farmer name, approve/reject bookings, and update sample testing progress.",
    tag="📋 Admin Appointment Control",
)

s_col, f_col, b_col = st.columns([2, 1.3, 1], vertical_alignment="bottom")
with s_col:
    search_query = st.text_input(
        "Search by Appointment ID or Farmer Name / ID",
        placeholder="e.g., APT-20261208 or Ramesh",
    )
with f_col:
    status_filter = st.selectbox(
        "Filter by Status",
        options=("All",) + db.APPOINTMENT_STATUSES,
    )
with b_col:
    if st.button("🛡️ Admin Dashboard", type="secondary", use_container_width=True):
        st.switch_page("pages/admin_dashboard.py")

appointments = db.list_all_appointments(
    search_query=search_query,
    status_filter=status_filter,
)

if not appointments:
    st.info("No appointments match the current search or filter.")
    st.stop()

st.caption(f"Showing {len(appointments)} appointment(s).")

table_df = pd.DataFrame(appointments)[
    [
        "appointment_id",
        "farmer_code",
        "farmer_name",
        "mobile",
        "preferred_lab",
        "appointment_date",
        "time_slot",
        "current_crop",
        "status",
    ]
].rename(
    columns={
        "appointment_id": "Appointment ID",
        "farmer_code": "Farmer ID",
        "farmer_name": "Farmer Name",
        "mobile": "Mobile",
        "preferred_lab": "Laboratory",
        "appointment_date": "Date",
        "time_slot": "Slot",
        "current_crop": "Crop",
        "status": "Status",
    }
)
st.dataframe(table_df, use_container_width=True, hide_index=True)

st.markdown("---")
st.markdown("### Update Appointment Status & Remarks")

option_map = {
    f"{a['appointment_id']} — {a['farmer_name']} ({a['status']})": a
    for a in appointments
}
selected_label = st.selectbox(
    "Select an Appointment to Manage",
    options=list(option_map.keys()),
)
selected = option_map[selected_label]

badge = ui_theme.status_badge_html(selected["status"])
st.markdown(
    f"""
<div class="info-card">
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">
        <div>
            <strong style="font-size:1.1rem;color:#14532D;">{html.escape(selected['appointment_id'])}</strong>
            <span style="color:#374151;"> &middot; Farmer: {html.escape(selected['farmer_name'])} ({html.escape(selected['farmer_code'])})</span>
        </div>
        <div>{badge}</div>
    </div>
    <p style="margin:0.55rem 0 0 0;color:#374151;font-size:0.93rem;line-height:1.55;">
        <strong>Mobile:</strong> {html.escape(selected['mobile'])} &nbsp;|&nbsp;
        <strong>Email:</strong> {html.escape(selected['farmer_email'])}<br>
        <strong>Location:</strong> {html.escape(selected['farm_location'])}, {html.escape(selected['village'])}, {html.escape(selected['district'])}, {html.escape(selected['state'])}<br>
        <strong>Farm Size:</strong> {selected['farm_size_acres']} acres &nbsp;|&nbsp;
        <strong>Soil Type:</strong> {html.escape(selected['soil_type'])} &nbsp;|&nbsp;
        <strong>Crop:</strong> {html.escape(selected['current_crop'])}<br>
        <strong>Laboratory:</strong> {html.escape(selected['preferred_lab'])} &nbsp;|&nbsp;
        <strong>Date &amp; Slot:</strong> {html.escape(selected['appointment_date'])} ({html.escape(selected['time_slot'])})<br>
        <strong>Farmer Notes:</strong> {html.escape(selected['additional_info'] or 'None')}
    </p>
</div>
    """,
    unsafe_allow_html=True,
)

# Quick Approve / Reject actions for Pending appointments
if selected["status"] == "Pending":
    q1, q2, _ = st.columns([1, 1, 2])
    with q1:
        if st.button("✅ Quick Approve", type="primary", use_container_width=True):
            db.update_appointment_status(
                selected["appointment_id"],
                "Approved",
                selected.get("admin_notes") or "Appointment approved. Please bring your soil sample on the scheduled date.",
            )
            st.success(f"Appointment {selected['appointment_id']} approved.")
            st.rerun()
    with q2:
        if st.button("❌ Quick Reject", type="secondary", use_container_width=True):
            db.update_appointment_status(
                selected["appointment_id"],
                "Rejected",
                selected.get("admin_notes") or "Appointment could not be accommodated for the selected slot.",
            )
            st.warning(f"Appointment {selected['appointment_id']} rejected.")
            st.rerun()

with st.form("update_appointment_status_form"):
    current_idx = db.APPOINTMENT_STATUSES.index(selected["status"])
    new_status = st.selectbox(
        "Update Testing Status",
        options=db.APPOINTMENT_STATUSES,
        index=current_idx,
    )
    admin_notes = st.text_area(
        "Administrator Remarks / Update for Farmer",
        value=selected.get("admin_notes") or "",
        placeholder="e.g., Soil sample received at lab counter. Nutrient testing underway.",
        height=95,
    )
    save_btn = st.form_submit_button("💾 Save Status Update", type="primary")
    if save_btn:
        db.update_appointment_status(
            selected["appointment_id"],
            new_status,
            admin_notes,
        )
        st.success(
            f"✅ Updated {selected['appointment_id']} to **{new_status}**."
        )
        st.rerun()
