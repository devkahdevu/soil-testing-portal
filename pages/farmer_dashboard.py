"""
SoilCare Portal — Farmer Dashboard
Personal hub showing farmer statistics, quick navigation, recent appointments,
and editable farmer profile details.
"""

from __future__ import annotations

import html
import streamlit as st

import auth
import database as db
import ui_theme

farmer = auth.require_farmer()

ui_theme.render_page_header(
    title=f"Welcome back, {farmer['full_name']}!",
    subtitle=(
        f"Farmer ID: {farmer['farmer_code']}  |  "
        f"{farmer['village']}, {farmer['district']}, {farmer['state']}"
    ),
    tag="🌾 Farmer Dashboard",
)

stats = db.get_farmer_dashboard_stats(farmer["id"])

ui_theme.render_metric_cards(
    [
        ("Total Appointments", stats["total_appointments"], "All soil test bookings"),
        (
            "Pending Appointments",
            stats["pending_appointments"],
            f"{stats['active_tests']} currently in lab process",
        ),
        ("Completed Tests", stats["completed_tests"], "Soil testing finished"),
        ("Available Soil Reports", stats["available_reports"], "Ready to view & download"),
    ]
)

st.markdown("### Quick Actions")
nav_c1, nav_c2, nav_c3, nav_c4 = st.columns(4, gap="medium")
with nav_c1:
    if st.button("📅 Book Appointment", type="primary", use_container_width=True):
        st.switch_page("pages/book_appointment.py")
with nav_c2:
    if st.button("🔍 My Appointments", type="secondary", use_container_width=True):
        st.switch_page("pages/my_appointments.py")
with nav_c3:
    if st.button("📄 My Soil Reports", type="secondary", use_container_width=True):
        st.switch_page("pages/my_reports.py")
with nav_c4:
    if st.button("🏠 Homepage", type="secondary", use_container_width=True):
        st.session_state["pending_redirect"] = "HOME"
        st.rerun()

st.markdown("<br>", unsafe_allow_html=True)

tab_recent, tab_profile = st.tabs(["📋 Recent Appointments & Tracking", "👤 My Profile"])

with tab_recent:
    appointments = db.get_farmer_appointments(farmer["id"])
    if not appointments:
        st.info(
            "You haven't booked any soil testing appointments yet. "
            "Click **📅 Book Appointment** above to schedule your first soil test!"
        )
    else:
        st.caption(f"Showing {min(len(appointments), 5)} of {len(appointments)} appointment(s).")
        for appt in appointments[:5]:
            badge = ui_theme.status_badge_html(appt["status"])
            notes_html = (
                f"<p style='margin:0.45rem 0 0 0;color:#14532D;font-size:0.88rem;'>"
                f"<strong>Admin Update:</strong> {html.escape(appt['admin_notes'])}</p>"
                if appt.get("admin_notes")
                else ""
            )
            st.markdown(
                f"""
<div class="info-card">
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">
        <div>
            <strong style="color:#14532D;font-size:1.05rem;">{html.escape(appt['appointment_id'])}</strong>
            <span style="color:#374151;font-size:0.88rem;"> &middot; {html.escape(appt['preferred_lab'])}</span>
        </div>
        <div>{badge}</div>
    </div>
    <p style="margin:0.45rem 0 0 0;color:#374151;font-size:0.92rem;">
        <strong>Date:</strong> {html.escape(appt['appointment_date'])} ({html.escape(appt['time_slot'])})
        &nbsp;|&nbsp; <strong>Crop:</strong> {html.escape(appt['current_crop'])}
        &nbsp;|&nbsp; <strong>Farm Size:</strong> {appt['farm_size_acres']} acres
    </p>
    {notes_html}
</div>
                """,
                unsafe_allow_html=True,
            )

        if st.button("View & Track All Appointments →", type="secondary"):
            st.switch_page("pages/my_appointments.py")

with tab_profile:
    st.markdown("#### Farmer Account Details")
    info_c1, info_c2 = st.columns(2)
    with info_c1:
        st.text_input("Farmer ID", value=farmer["farmer_code"], disabled=True)
    with info_c2:
        st.text_input("Registered Email", value=farmer["email"], disabled=True)

    with st.form("farmer_profile_update_form"):
        p_col1, p_col2 = st.columns(2)
        with p_col1:
            upd_name = st.text_input("Full Name", value=farmer["full_name"])
            upd_village = st.text_input("Village", value=farmer["village"])
            upd_state = st.text_input("State", value=farmer["state"])
        with p_col2:
            upd_mobile = st.text_input("Mobile Number (10 digits)", value=farmer["mobile"])
            upd_district = st.text_input("District", value=farmer["district"])

        save_profile = st.form_submit_button("💾 Save Profile Changes", type="primary")
        if save_profile:
            ok_mob, clean_mob = auth.validate_mobile(upd_mobile)
            if len(upd_name.strip()) < 2:
                st.error("Full name must be at least 2 characters.")
            elif not ok_mob:
                st.error(clean_mob)
            elif any(len(v.strip()) < 2 for v in (upd_village, upd_district, upd_state)):
                st.error("Village, District, and State are required.")
            else:
                existing = db.get_farmer_by_mobile(clean_mob)
                if existing is not None and int(existing["id"]) != int(farmer["id"]):
                    st.error("Another account already uses this mobile number.")
                else:
                    updated = db.update_farmer_profile(
                        farmer["id"],
                        full_name=upd_name,
                        mobile=clean_mob,
                        village=upd_village,
                        district=upd_district,
                        state=upd_state,
                    )
                    if updated:
                        st.session_state["user_name"] = updated["full_name"]
                        st.success("✅ Your profile has been updated!")
                        st.rerun()
