"""
SoilCare Portal — Book Soil Testing Appointment
Allows authenticated farmers to schedule a soil testing appointment,
validates inputs and dates, generates a unique Appointment ID, and saves to SQLite.
"""

from __future__ import annotations

import html
from datetime import date, timedelta
import streamlit as st

import auth
import database as db
import ui_theme

farmer = auth.require_farmer()

ui_theme.render_page_header(
    title="Book Soil Testing Appointment",
    subtitle="Fill in your farm and sample details below to schedule a certified lab test.",
    tag="📅 Appointment Booking",
)

# Show recent booking confirmation if just created
last_booking = st.session_state.pop("last_booked_appointment", None)
if last_booking:
    badge = ui_theme.status_badge_html(last_booking["status"])
    st.markdown(
        f"""
<div class="info-card" style="background-color:#ECFDF5;border:1.5px solid #16A34A;">
    <h3 style="color:#14532D;margin:0 0 0.5rem 0;">✅ Appointment Booked Successfully!</h3>
    <p style="margin:0 0 0.45rem 0;color:#1F2937;">
        <strong>Appointment ID:</strong> <code style="font-size:1rem;">{html.escape(last_booking['appointment_id'])}</code>
        &nbsp;&nbsp;{badge}
    </p>
    <p style="margin:0;color:#374151;font-size:0.94rem;">
        <strong>Laboratory:</strong> {html.escape(last_booking['preferred_lab'])}<br>
        <strong>Scheduled Date &amp; Slot:</strong> {html.escape(last_booking['appointment_date'])} &middot; {html.escape(last_booking['time_slot'])}
    </p>
</div>
        """,
        unsafe_allow_html=True,
    )
    c1, c2, _ = st.columns([1.2, 1.2, 2])
    with c1:
        if st.button("🔍 Track This Appointment", type="primary", use_container_width=True):
            st.switch_page("pages/my_appointments.py")
    with c2:
        if st.button("📊 Back to Dashboard", type="secondary", use_container_width=True):
            st.switch_page("pages/farmer_dashboard.py")

with st.form("book_appointment_form", clear_on_submit=False):
    st.markdown("#### 1. Farmer & Farm Location Details")
    col1, col2 = st.columns(2, gap="medium")
    with col1:
        farmer_name = st.text_input(
            "Farmer Name *",
            value=farmer["full_name"],
            help="Automatically populated from your farmer profile.",
        )
        farm_location = st.text_input(
            "Farm Location / Survey No. / Landmark *",
            placeholder="e.g., Survey No. 45, Near Canal Road",
        )
        district = st.text_input("District *", value=farmer["district"])
    with col2:
        mobile = st.text_input(
            "Mobile Number *",
            value=farmer["mobile"],
            help="10-digit mobile number for lab SMS/call updates.",
        )
        village = st.text_input("Village *", value=farmer["village"])
        state = st.text_input("State *", value=farmer["state"])

    st.markdown("#### 2. Soil & Crop Details")
    col3, col4, col5 = st.columns(3, gap="medium")
    with col3:
        farm_size_acres = st.number_input(
            "Farm Size (in acres) *",
            min_value=0.1,
            max_value=10000.0,
            value=2.0,
            step=0.5,
            format="%.2f",
        )
    with col4:
        soil_type = st.selectbox("Soil Type *", options=db.SOIL_TYPES)
    with col5:
        current_crop = st.text_input(
            "Crop Currently Grown *",
            placeholder="e.g., Wheat, Rice, Cotton, Sugarcane",
        )

    st.markdown("#### 3. Laboratory & Schedule")
    col6, col7, col8 = st.columns(3, gap="medium")
    with col6:
        preferred_lab = st.selectbox(
            "Preferred Testing Laboratory *",
            options=db.TESTING_LABS,
        )
    with col7:
        appointment_date = st.date_input(
            "Preferred Appointment Date *",
            value=date.today() + timedelta(days=1),
            min_value=date.today(),
            help="Past dates cannot be selected.",
        )
    with col8:
        time_slot = st.selectbox(
            "Preferred Time Slot *",
            options=db.TIME_SLOTS,
        )

    additional_info = st.text_area(
        "Additional Information (Optional)",
        placeholder="Mention any visible crop issues, recent fertilizer use, or sample notes...",
        height=90,
    )

    submitted = st.form_submit_button(
        "📅 Confirm & Book Appointment",
        type="primary",
        use_container_width=True,
    )

    if submitted:
        ok, err_msg = auth.validate_appointment_inputs(
            farmer_name=farmer_name,
            mobile=mobile,
            farm_location=farm_location,
            village=village,
            district=district,
            state=state,
            farm_size_acres=float(farm_size_acres),
            soil_type=soil_type,
            current_crop=current_crop,
            preferred_lab=preferred_lab,
            appointment_date=appointment_date,
            time_slot=time_slot,
        )
        if not ok:
            st.error(f"❌ {err_msg}")
        else:
            _, clean_mobile = auth.validate_mobile(mobile)
            created = db.create_appointment(
                farmer_id=farmer["id"],
                farmer_name=farmer_name,
                mobile=clean_mobile,
                farm_location=farm_location,
                village=village,
                district=district,
                state=state,
                farm_size_acres=float(farm_size_acres),
                soil_type=soil_type,
                current_crop=current_crop,
                preferred_lab=preferred_lab,
                appointment_date=appointment_date.isoformat(),
                time_slot=time_slot,
                additional_info=additional_info,
            )
            st.session_state["last_booked_appointment"] = created
            st.rerun()
