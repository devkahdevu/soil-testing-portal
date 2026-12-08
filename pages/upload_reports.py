"""
SoilCare Portal — Upload & Manage Soil Testing Reports (Admin)
Allows administrators to upload validated PDF reports with soil nutrient
parameters linked to a registered farmer and appointment, and manage records.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

import auth
import database as db
import ui_theme

admin = auth.require_admin()

ui_theme.render_page_header(
    title="Soil Testing Report Management",
    subtitle="Upload PDF soil health reports with lab nutrient parameters and manage existing records.",
    tag="📤 Admin Report Upload",
)

top_c1, top_c2, _ = st.columns([1.2, 1.2, 2])
with top_c1:
    if st.button("🛡️ Admin Dashboard", type="secondary", use_container_width=True):
        st.switch_page("pages/admin_dashboard.py")
with top_c2:
    if st.button("📋 Manage Appointments", type="secondary", use_container_width=True):
        st.switch_page("pages/manage_appointments.py")

all_appointments = db.list_all_appointments()
eligible_appointments = [a for a in all_appointments if a["status"] != "Rejected"]

st.markdown("### Upload New Soil Test Report")

if not eligible_appointments:
    st.info(
        "No eligible farmer appointments are available yet. "
        "Once a farmer books an appointment (non-rejected), you can upload their soil test report here."
    )
else:
    appt_options = {
        (
            f"{a['appointment_id']} — {a['farmer_name']} ({a['farmer_code']}) "
            f"| {a['preferred_lab']} | {a['status']}"
        ): a
        for a in eligible_appointments
    }
    selected_label = st.selectbox(
        "Select Farmer Appointment *",
        options=list(appt_options.keys()),
    )
    selected_appt = appt_options[selected_label]

    with st.form("upload_soil_report_form", clear_on_submit=True):
        st.markdown("#### Soil Laboratory Parameters")
        p1, p2, p3 = st.columns(3, gap="medium")
        with p1:
            soil_ph = st.number_input(
                "Soil pH *", min_value=0.0, max_value=14.0, value=6.8, step=0.1, format="%.2f"
            )
            potassium = st.number_input(
                "Potassium (K) [kg/ha] *", min_value=0.0, max_value=5000.0, value=190.0, step=1.0, format="%.1f"
            )
        with p2:
            nitrogen = st.number_input(
                "Nitrogen (N) [kg/ha] *", min_value=0.0, max_value=5000.0, value=280.0, step=1.0, format="%.1f"
            )
            organic_carbon = st.number_input(
                "Organic Carbon (%) *", min_value=0.0, max_value=20.0, value=0.65, step=0.05, format="%.2f"
            )
        with p3:
            phosphorus = st.number_input(
                "Phosphorus (P) [kg/ha] *", min_value=0.0, max_value=5000.0, value=22.0, step=1.0, format="%.1f"
            )
            electrical_conductivity = st.number_input(
                "Electrical Conductivity (EC) [dS/m] *", min_value=0.0, max_value=50.0, value=0.45, step=0.05, format="%.2f"
            )

        remarks = st.text_area(
            "Agronomist Recommendations & Remarks (Optional)",
            placeholder="e.g., Soil pH is balanced. Apply basal compost and recommended NPK dosage.",
            height=90,
        )
        uploaded_pdf = st.file_uploader(
            "Upload Soil Testing Report PDF *",
            type=["pdf"],
            help="Maximum size 10 MB. Must be a valid PDF document.",
        )
        mark_completed = st.checkbox(
            "Mark linked appointment status as Completed",
            value=True,
        )

        submit_report = st.form_submit_button(
            "📤 Publish Soil Test Report",
            type="primary",
            use_container_width=True,
        )

        if submit_report:
            if uploaded_pdf is None:
                st.error("❌ Please select a PDF report file to upload.")
            else:
                pdf_bytes = uploaded_pdf.getvalue()
                ok_pdf, pdf_msg = auth.validate_pdf_upload(uploaded_pdf.name, pdf_bytes)
                if not ok_pdf:
                    st.error(f"❌ {pdf_msg}")
                else:
                    report_id = db.generate_new_report_id()
                    stored_filename, stored_rel_path = db.save_report_pdf_bytes(
                        report_id, pdf_bytes
                    )
                    try:
                        created = db.create_soil_report(
                            report_id=report_id,
                            appointment_id=selected_appt["appointment_id"],
                            farmer_id=int(selected_appt["farmer_id"]),
                            soil_ph=float(soil_ph),
                            nitrogen=float(nitrogen),
                            phosphorus=float(phosphorus),
                            potassium=float(potassium),
                            organic_carbon=float(organic_carbon),
                            electrical_conductivity=float(electrical_conductivity),
                            pdf_filename=stored_filename,
                            pdf_path=stored_rel_path,
                            remarks=remarks,
                            uploaded_by=int(admin["id"]),
                            mark_completed=mark_completed,
                        )
                    except Exception as exc:
                        db.delete_report_pdf_file(stored_rel_path)
                        st.error(f"❌ Could not save soil report: {exc}")
                    else:
                        st.success(
                            f"✅ Soil report **{created['report_id']}** published for "
                            f"**{selected_appt['farmer_name']}** "
                            f"(Appointment `{created['appointment_id']}`)."
                        )
                        st.rerun()

st.markdown("---")
st.markdown("### Manage Uploaded Report Records")

rep_search = st.text_input(
    "Search Reports",
    placeholder="Search by Report ID, Appointment ID, Farmer Name, or Farmer ID",
)
reports = db.list_all_reports(search_query=rep_search)

if not reports:
    st.info("No soil test reports have been uploaded yet.")
else:
    st.caption(f"Total matching reports: {len(reports)}")
    reports_df = pd.DataFrame(reports)[
        [
            "report_id",
            "appointment_id",
            "farmer_code",
            "farmer_name",
            "soil_ph",
            "nitrogen",
            "phosphorus",
            "potassium",
            "organic_carbon",
            "electrical_conductivity",
            "created_at",
        ]
    ].rename(
        columns={
            "report_id": "Report ID",
            "appointment_id": "Appointment ID",
            "farmer_code": "Farmer ID",
            "farmer_name": "Farmer Name",
            "soil_ph": "pH",
            "nitrogen": "N",
            "phosphorus": "P",
            "potassium": "K",
            "organic_carbon": "OC (%)",
            "electrical_conductivity": "EC (dS/m)",
            "created_at": "Uploaded On",
        }
    )
    st.dataframe(reports_df, use_container_width=True, hide_index=True)

    rep_map = {
        f"{r['report_id']} — {r['farmer_name']} ({r['appointment_id']})": r
        for r in reports
    }
    chosen_label = st.selectbox("Select Report Record", options=list(rep_map.keys()))
    chosen_rep = rep_map[chosen_label]

    act_c1, act_c2, _ = st.columns([1.2, 1.2, 2])
    with act_c1:
        pdf_data = db.read_report_pdf_bytes(chosen_rep["pdf_path"])
        if pdf_data:
            st.download_button(
                label="⬇️ Download PDF",
                data=pdf_data,
                file_name=chosen_rep["pdf_filename"],
                mime="application/pdf",
                type="primary",
                use_container_width=True,
            )
        else:
            st.warning("PDF file missing on disk.")
    with act_c2:
        if st.button("🗑️ Delete Report Record", type="secondary", use_container_width=True):
            deleted = db.delete_soil_report(chosen_rep["report_id"])
            if deleted:
                db.delete_report_pdf_file(deleted["pdf_path"])
                st.success(f"Deleted report {chosen_rep['report_id']}.")
                st.rerun()
