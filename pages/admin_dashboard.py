"""
SoilCare Portal — Administrator Login & Dashboard
Provides role-protected administrator authentication (including secure first-time
admin setup when no admin exists), portal statistics, and registered farmers directory.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

import auth
import database as db
import ui_theme


def _render_admin_login_or_setup() -> None:
    """Display First-Time Admin Setup (if 0 admins exist) or Admin Login form."""
    if auth.is_farmer_logged_in():
        st.error(
            "🔒 Access Denied: You are logged in as a Farmer. "
            "Administrator tools are restricted to authorized lab administrators."
        )
        if st.button("📊 Return to Farmer Dashboard", type="primary"):
            st.switch_page("pages/farmer_dashboard.py")
        st.stop()

    ui_theme.render_page_header(
        title="Administrator Portal",
        subtitle="Authorized SoilCare lab staff access for appointment management and report publishing.",
        tag="🛡️ Role-Protected Admin Access",
    )

    admin_count = db.count_admins()

    if admin_count == 0:
        st.warning(
            "⚙️ **First-Time Administrator Setup**: No administrator account exists in the database yet. "
            "Create the initial administrator account below (or configure environment variables / "
            "`.streamlit/secrets.toml` as described in `README.md`)."
        )
        with st.form("first_admin_setup_form"):
            c1, c2 = st.columns(2)
            with c1:
                full_name = st.text_input("Full Name *", placeholder="e.g., Dr. Asha Patel")
                email = st.text_input("Admin Email *", placeholder="admin@soilcare.org")
            with c2:
                username = st.text_input("Username *", placeholder="e.g., soilcare_admin")
                password = st.text_input("Password (min 8 chars, letter + number) *", type="password")
            confirm_pw = st.text_input("Confirm Password *", type="password")

            submitted = st.form_submit_button(
                "🛡️ Create First Administrator Account",
                type="primary",
                use_container_width=True,
            )
            if submitted:
                ok, msg, admin = auth.register_admin(
                    username=username,
                    full_name=full_name,
                    email=email,
                    password=password,
                    confirm_password=confirm_pw,
                    allow_only_when_empty=True,
                )
                if ok and admin is not None:
                    auth.login_admin_session(admin)
                    st.session_state["pending_redirect"] = "pages/admin_dashboard.py"
                    st.success(f"✅ {msg}")
                    st.rerun()
                else:
                    st.error(f"❌ {msg}")
        st.stop()

    # Standard Admin Login Form
    col_left, col_center, col_right = st.columns([0.8, 1.6, 0.8])
    with col_center:
        st.markdown(
            """
<div class="info-card">
    <h3 style="color:#14532D;margin:0 0 0.35rem 0;">🔑 Administrator Sign In</h3>
    <p style="color:#374151;font-size:0.9rem;margin:0;">
        Sign in with your administrator username or email address.
    </p>
</div>
            """,
            unsafe_allow_html=True,
        )
        with st.form("admin_login_form"):
            identifier = st.text_input("Username or Email")
            password = st.text_input("Password", type="password")
            login_btn = st.form_submit_button(
                "🔐 Sign In as Administrator",
                type="primary",
                use_container_width=True,
            )
            if login_btn:
                ok, msg, admin = auth.authenticate_admin(identifier, password)
                if ok and admin is not None:
                    auth.login_admin_session(admin)
                    st.session_state["pending_redirect"] = "pages/admin_dashboard.py"
                    st.rerun()
                else:
                    st.error(f"❌ {msg}")

        if st.button("🏠 Back to Homepage", type="secondary", use_container_width=True):
            st.session_state["pending_redirect"] = "HOME"
            st.rerun()
    st.stop()


# -----------------------------------------------------------------------------
# Main Page Logic
# -----------------------------------------------------------------------------
if not auth.is_admin_logged_in():
    _render_admin_login_or_setup()

admin = auth.require_admin()

ui_theme.render_page_header(
    title=f"Admin Dashboard — {admin['full_name']}",
    subtitle=f"Signed in as @{admin['username']} ({admin['email']})",
    tag="🛡️ SoilCare Administration",
)

stats = db.get_admin_dashboard_stats()

ui_theme.render_metric_cards(
    [
        ("Registered Farmers", stats["total_farmers"], "Verified farmer accounts"),
        ("Total Appointments", stats["total_appointments"], f"{stats['pending']} awaiting review"),
        (
            "Active / In Lab",
            stats["approved"] + stats["in_testing"],
            f"{stats['completed']} completed",
        ),
        ("Soil Reports", stats["total_reports"], "Uploaded PDF reports"),
    ]
)

st.markdown("### Administration Tools")
a1, a2, a3 = st.columns(3, gap="medium")
with a1:
    if st.button("📋 Manage Appointments", type="primary", use_container_width=True):
        st.switch_page("pages/manage_appointments.py")
with a2:
    if st.button("📤 Upload & Manage Reports", type="secondary", use_container_width=True):
        st.switch_page("pages/upload_reports.py")
with a3:
    if st.button("🏠 Portal Homepage", type="secondary", use_container_width=True):
        st.session_state["pending_redirect"] = "HOME"
        st.rerun()

st.markdown("<br>", unsafe_allow_html=True)

tab_stats, tab_farmers, tab_admins = st.tabs(
    ["📊 Appointment Statistics", "🌾 Registered Farmers", "🛡️ Admin Accounts"]
)

with tab_stats:
    status_counts = {
        "Pending": stats["pending"],
        "Approved": stats["approved"],
        "In Testing": stats["in_testing"],
        "Completed": stats["completed"],
        "Rejected": stats["rejected"],
    }
    chart_df = pd.DataFrame(
        {"Status": list(status_counts.keys()), "Appointments": list(status_counts.values())}
    ).set_index("Status")

    c_chart, c_table = st.columns([1.4, 1], gap="large")
    with c_chart:
        st.markdown("#### Appointments by Status")
        st.bar_chart(chart_df, color="#16A34A")
    with c_table:
        st.markdown("#### Status Summary")
        st.dataframe(chart_df.reset_index(), use_container_width=True, hide_index=True)

with tab_farmers:
    farmer_search = st.text_input(
        "Search Farmers",
        placeholder="Search by Farmer Name, Farmer ID, Mobile, Email, or District",
    )
    farmers = db.list_all_farmers(search_query=farmer_search)
    if not farmers:
        st.info("No registered farmers found.")
    else:
        st.caption(f"Total matching farmers: {len(farmers)}")
        farmers_df = pd.DataFrame(farmers)[
            [
                "farmer_code",
                "full_name",
                "mobile",
                "email",
                "village",
                "district",
                "state",
                "created_at",
            ]
        ].rename(
            columns={
                "farmer_code": "Farmer ID",
                "full_name": "Full Name",
                "mobile": "Mobile",
                "email": "Email",
                "village": "Village",
                "district": "District",
                "state": "State",
                "created_at": "Registered On",
            }
        )
        st.dataframe(farmers_df, use_container_width=True, hide_index=True)

with tab_admins:
    admins = db.list_all_admins()
    admins_df = pd.DataFrame(admins)[
        ["username", "full_name", "email", "role", "created_at"]
    ].rename(
        columns={
            "username": "Username",
            "full_name": "Full Name",
            "email": "Email",
            "role": "Role",
            "created_at": "Created On",
        }
    )
    st.dataframe(admins_df, use_container_width=True, hide_index=True)

    with st.expander("➕ Add Another Administrator"):
        with st.form("add_admin_form", clear_on_submit=True):
            ac1, ac2 = st.columns(2)
            with ac1:
                new_name = st.text_input("Full Name *")
                new_email = st.text_input("Email *")
            with ac2:
                new_user = st.text_input("Username *")
                new_pass = st.text_input("Password *", type="password")
            new_confirm = st.text_input("Confirm Password *", type="password")
            if st.form_submit_button("Create Admin Account", type="primary"):
                ok, msg, _ = auth.register_admin(
                    username=new_user,
                    full_name=new_name,
                    email=new_email,
                    password=new_pass,
                    confirm_password=new_confirm,
                    allow_only_when_empty=False,
                )
                if ok:
                    st.success(f"✅ {msg}")
                    st.rerun()
                else:
                    st.error(f"❌ {msg}")
