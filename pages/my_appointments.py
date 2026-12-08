"""
SoilCare Portal — My Appointments & Soil Sample Tracking
Allows farmers to view all their appointments, search by Appointment ID,
check scheduled date and lab, track sample testing status, and view admin updates.
"""

from __future__ import annotations

import html
import pandas as pd
import streamlit as st

import auth
import database as db
import ui_theme

farmer = auth.require_farmer()

ui_theme.render_page_header(
    title="My Appointments & Sample Tracking",
    subtitle="Search by Appointment ID and track live lab progress and administrator updates.",
    tag="🔍 Appointment Tracking",
)

PROGRESS_STAGES = [
    "Pending",
    "Approved",
    "Sample Submitted",
    "Testing in Progress",
    "Completed",
]


def _render_stage_tracker(current_status: str) -> str:
    """Build a beginner-friendly HTML step tracker for appointment progress."""
    if current_status == "Rejected":
        return (
            '<div style="margin-top:0.65rem;padding:0.55rem 0.85rem;'
            'background:#FEF2F2;border:1px solid #FECACA;border-radius:10px;'
            'color:#991B1B;font-size:0.86rem;font-weight:600;">'
            "❌ This appointment request was rejected. Please review the admin remarks below or book a new slot."
            "</div>"
        )

    current_idx = (
        PROGRESS_STAGES.index(current_status)
        if current_status in PROGRESS_STAGES
        else 0
    )
    pills = []
    for idx, stage in enumerate(PROGRESS_STAGES):
        if idx < current_idx:
            style = "background:#DCFCE7;color:#14532D;border:1px solid #86EFAC;"
            prefix = "✓ "
        elif idx == current_idx:
            style = "background:#14532D;color:#FFFFFF;border:1px solid #14532D;"
            prefix = "● "
        else:
            style = "background:#F3F4F6;color:#374151;border:1px solid #D1D5DB;"
            prefix = ""
        pills.append(
            f'<span style="display:inline-block;padding:0.25rem 0.65rem;'
            f'border-radius:999px;font-size:0.78rem;font-weight:600;{style}">'
            f"{prefix}{html.escape(stage)}</span>"
        )
    return (
        '<div style="display:flex;flex-wrap:wrap;gap:0.45rem;margin-top:0.75rem;">'
        + "".join(pills)
        + "</div>"
    )


search_col, filter_col, action_col = st.columns([2, 1.3, 1], vertical_alignment="bottom")
with search_col:
    search_id = st.text_input(
        "Search by Appointment ID",
        placeholder="e.g., APT-20261208-A1B2",
    )
with filter_col:
    status_filter = st.selectbox(
        "Filter by Status",
        options=("All",) + db.APPOINTMENT_STATUSES,
    )
with action_col:
    if st.button("📅 New Booking", type="primary", use_container_width=True):
        st.switch_page("pages/book_appointment.py")

appointments = db.get_farmer_appointments(
    farmer["id"],
    search_appointment_id=search_id,
    status_filter=status_filter,
)

if not appointments:
    st.info(
        "No matching appointments found. "
        "Try clearing the search filter or book a new soil testing appointment."
    )
else:
    st.caption(f"Showing {len(appointments)} appointment(s).")

    for appt in appointments:
        badge = ui_theme.status_badge_html(appt["status"])
        tracker_html = _render_stage_tracker(appt["status"])
        notes_text = appt.get("admin_notes") or "No updates from lab administrator yet."
        report_html = ""
        if appt.get("report_id"):
            report_html = (
                f'<p style="margin:0.5rem 0 0 0;font-size:0.9rem;color:#14532D;">'
                f"<strong>Soil Report Available:</strong> <code>{html.escape(appt['report_id'])}</code> "
                f"(Open <strong>My Soil Reports</strong> to view &amp; download PDF)</p>"
            )

        st.markdown(
            f"""
<div class="info-card">
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">
        <div>
            <strong style="font-size:1.1rem;color:#14532D;">{html.escape(appt['appointment_id'])}</strong>
            <span style="color:#374151;font-size:0.9rem;"> &middot; {html.escape(appt['preferred_lab'])}</span>
        </div>
        <div>{badge}</div>
    </div>
    <p style="margin:0.55rem 0 0 0;color:#374151;font-size:0.93rem;line-height:1.55;">
        <strong>Appointment Date:</strong> {html.escape(appt['appointment_date'])} ({html.escape(appt['time_slot'])})<br>
        <strong>Farm:</strong> {html.escape(appt['farm_location'])}, {html.escape(appt['village'])}, {html.escape(appt['district'])}, {html.escape(appt['state'])}
        &nbsp;|&nbsp; <strong>Size:</strong> {appt['farm_size_acres']} acres
        &nbsp;|&nbsp; <strong>Soil:</strong> {html.escape(appt['soil_type'])}
        &nbsp;|&nbsp; <strong>Crop:</strong> {html.escape(appt['current_crop'])}
    </p>
    {tracker_html}
    <p style="margin:0.75rem 0 0 0;padding:0.65rem 0.85rem;background:#F9FAFB;border:1px solid #E5E7EB;border-radius:10px;color:#374151;font-size:0.89rem;">
        <strong>Lab / Admin Update:</strong> {html.escape(notes_text)}
        <span style="color:#374151;font-size:0.8rem;"> (Last updated: {html.escape(appt['updated_at'])})</span>
    </p>
    {report_html}
</div>
            """,
            unsafe_allow_html=True,
        )

    with st.expander("📊 View Summary Table"):
        df = pd.DataFrame(appointments)[
            [
                "appointment_id",
                "appointment_date",
                "time_slot",
                "preferred_lab",
                "current_crop",
                "status",
                "admin_notes",
                "updated_at",
            ]
        ].rename(
            columns={
                "appointment_id": "Appointment ID",
                "appointment_date": "Date",
                "time_slot": "Time Slot",
                "preferred_lab": "Laboratory",
                "current_crop": "Crop",
                "status": "Status",
                "admin_notes": "Admin Updates",
                "updated_at": "Last Updated",
            }
        )
        st.dataframe(df, use_container_width=True, hide_index=True)
