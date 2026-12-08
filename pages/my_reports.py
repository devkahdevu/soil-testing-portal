"""
SoilCare Portal — My Soil Test Reports
Allows authenticated farmers to view their own soil parameter test results
and safely download their certified PDF soil reports.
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
    title="My Soil Health Reports",
    subtitle="View your soil nutrient parameters and download official PDF laboratory reports.",
    tag="📄 Soil Reports",
)


def _ph_label(ph: float) -> str:
    if ph < 6.0:
        return "Acidic"
    if ph <= 7.5:
        return "Optimal / Neutral"
    return "Alkaline"


search_query = st.text_input(
    "Search by Report ID or Appointment ID",
    placeholder="e.g., RPT-20261208-C3D4 or APT-...",
)

reports = db.get_farmer_reports(farmer["id"], search_query=search_query)

if not reports:
    st.info(
        "No soil test reports are available for your account yet. "
        "Once the lab completes testing your soil sample, your report will appear here."
    )
else:
    st.caption(f"Found {len(reports)} soil test report(s) linked to your account.")

    for rep in reports:
        # Strict ownership verification before displaying or offering download
        verified = db.get_report_for_farmer(rep["report_id"], farmer["id"])
        if verified is None:
            continue

        ph_note = _ph_label(float(verified["soil_ph"]))
        remarks_text = verified.get("remarks") or "Follow standard balanced crop nutrient practices."

        st.markdown(
            f"""
<div class="info-card">
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">
        <div>
            <strong style="font-size:1.1rem;color:#14532D;">Report {html.escape(verified['report_id'])}</strong>
            <span style="color:#374151;font-size:0.9rem;"> &middot; Appointment: <code>{html.escape(verified['appointment_id'])}</code></span>
        </div>
        <span class="status-badge" style="background:#D1FAE5;color:#14532D;">📄 Certified Report</span>
    </div>
    <p style="margin:0.45rem 0 0.25rem 0;color:#374151;font-size:0.92rem;">
        <strong>Laboratory:</strong> {html.escape(verified['preferred_lab'])}
        &nbsp;|&nbsp; <strong>Test Date:</strong> {html.escape(verified['appointment_date'])}
        &nbsp;|&nbsp; <strong>Uploaded:</strong> {html.escape(verified['created_at'])}
    </p>
    <div class="param-grid">
        <div class="param-card">
            <p class="param-label">Soil pH ({ph_note})</p>
            <p class="param-val">{verified['soil_ph']:.2f} <span class="param-unit">pH</span></p>
        </div>
        <div class="param-card">
            <p class="param-label">Nitrogen (N)</p>
            <p class="param-val">{verified['nitrogen']:.1f} <span class="param-unit">kg/ha</span></p>
        </div>
        <div class="param-card">
            <p class="param-label">Phosphorus (P)</p>
            <p class="param-val">{verified['phosphorus']:.1f} <span class="param-unit">kg/ha</span></p>
        </div>
        <div class="param-card">
            <p class="param-label">Potassium (K)</p>
            <p class="param-val">{verified['potassium']:.1f} <span class="param-unit">kg/ha</span></p>
        </div>
        <div class="param-card">
            <p class="param-label">Organic Carbon (OC)</p>
            <p class="param-val">{verified['organic_carbon']:.2f} <span class="param-unit">%</span></p>
        </div>
        <div class="param-card">
            <p class="param-label">Electrical Conductivity (EC)</p>
            <p class="param-val">{verified['electrical_conductivity']:.2f} <span class="param-unit">dS/m</span></p>
        </div>
    </div>
    <p style="margin:0.5rem 0 0 0;padding:0.65rem 0.85rem;background:#F9FAFB;border:1px solid #E5E7EB;border-radius:10px;color:#374151;font-size:0.9rem;">
        <strong>Agronomist / Lab Remarks:</strong> {html.escape(remarks_text)}
    </p>
</div>
            """,
            unsafe_allow_html=True,
        )

        pdf_bytes = db.read_report_pdf_bytes(verified["pdf_path"])
        if pdf_bytes:
            st.download_button(
                label=f"⬇️ Download PDF Report ({verified['report_id']})",
                data=pdf_bytes,
                file_name=verified["pdf_filename"],
                mime="application/pdf",
                key=f"dl_{verified['report_id']}",
                type="primary",
            )
        else:
            st.warning(
                f"The PDF file for report {verified['report_id']} could not be located on disk."
            )

    with st.expander("📊 Compare My Soil Reports (Table View)"):
        df = pd.DataFrame(reports)[
            [
                "report_id",
                "appointment_id",
                "appointment_date",
                "soil_ph",
                "nitrogen",
                "phosphorus",
                "potassium",
                "organic_carbon",
                "electrical_conductivity",
            ]
        ].rename(
            columns={
                "report_id": "Report ID",
                "appointment_id": "Appointment ID",
                "appointment_date": "Test Date",
                "soil_ph": "pH",
                "nitrogen": "N (kg/ha)",
                "phosphorus": "P (kg/ha)",
                "potassium": "K (kg/ha)",
                "organic_carbon": "OC (%)",
                "electrical_conductivity": "EC (dS/m)",
            }
        )
        st.dataframe(df, use_container_width=True, hide_index=True)
