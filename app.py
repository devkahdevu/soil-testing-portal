"""
SoilCare Portal — Main Entrypoint & Homepage
Preserves the green-and-white SoilCare Portal homepage design while connecting
role-based navigation, Farmer Login/Registration, Appointment Booking,
Report Access, and the Administrator Portal.
"""

from __future__ import annotations

import html
import streamlit as st

import auth
import database as db
import ui_theme

# -----------------------------------------------------------------------------
# 1. Page Configuration (must be the first Streamlit command)
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="SoilCare Portal",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Initialize database & authentication state automatically on startup
db.init_db()
auth.init_auth_session()
auth.bootstrap_admin_from_env_or_secrets()

# Re-export shared styles for backwards compatibility
apply_custom_styles = ui_theme.apply_custom_styles


# -----------------------------------------------------------------------------
# 2. Homepage Sections
# -----------------------------------------------------------------------------
def render_navbar() -> None:
    """Render the SoilCare Portal logo and role-aware navigation menu."""
    brand_col, nav_col = st.columns([1.3, 2.5], vertical_alignment="center")

    with brand_col:
        st.markdown(
            """
<div class="navbar-brand">
    <div class="brand-badge">🌱</div>
    <div>
        <p class="brand-title">SoilCare Portal</p>
        <p class="brand-subtitle">Farmer Soil Testing &amp; Report Access</p>
    </div>
</div>
            """,
            unsafe_allow_html=True,
        )

    with nav_col:
        if auth.is_farmer_logged_in():
            c1, c2, c3, c4, c5 = st.columns(5)
            with c1:
                st.button("Home", key="nav_home_f", type="primary", use_container_width=True)
            with c2:
                if st.button("Dashboard", key="nav_dash_f", type="secondary", use_container_width=True):
                    st.switch_page("pages/farmer_dashboard.py")
            with c3:
                if st.button("Book Test", key="nav_book_f", type="secondary", use_container_width=True):
                    st.switch_page("pages/book_appointment.py")
            with c4:
                if st.button("My Reports", key="nav_rep_f", type="secondary", use_container_width=True):
                    st.switch_page("pages/my_reports.py")
            with c5:
                if st.button("Logout", key="nav_logout_f", type="secondary", use_container_width=True):
                    auth.logout_user()
                    st.rerun()

        elif auth.is_admin_logged_in():
            c1, c2, c3, c4, c5 = st.columns(5)
            with c1:
                st.button("Home", key="nav_home_a", type="primary", use_container_width=True)
            with c2:
                if st.button("Admin Hub", key="nav_dash_a", type="secondary", use_container_width=True):
                    st.switch_page("pages/admin_dashboard.py")
            with c3:
                if st.button("Appointments", key="nav_appt_a", type="secondary", use_container_width=True):
                    st.switch_page("pages/manage_appointments.py")
            with c4:
                if st.button("Reports", key="nav_rep_a", type="secondary", use_container_width=True):
                    st.switch_page("pages/upload_reports.py")
            with c5:
                if st.button("Logout", key="nav_logout_a", type="secondary", use_container_width=True):
                    auth.logout_user()
                    st.rerun()

        else:
            c1, c2, c3, c4, c5 = st.columns(5)
            with c1:
                if st.button("Home", key="nav_home_v", type="primary", use_container_width=True):
                    st.session_state["home_auth_panel"] = None
                    st.rerun()
            with c2:
                if st.button("Book Appointment", key="nav_book_v", type="secondary", use_container_width=True):
                    st.session_state["post_login_target"] = "pages/book_appointment.py"
                    st.session_state["home_auth_panel"] = "farmer_login"
                    st.rerun()
            with c3:
                if st.button("Farmer Login", key="nav_login_v", type="secondary", use_container_width=True):
                    st.session_state["post_login_target"] = "pages/farmer_dashboard.py"
                    st.session_state["home_auth_panel"] = "farmer_login"
                    st.rerun()
            with c4:
                if st.button("Register", key="nav_reg_v", type="secondary", use_container_width=True):
                    st.session_state["post_login_target"] = "pages/farmer_dashboard.py"
                    st.session_state["home_auth_panel"] = "farmer_register"
                    st.rerun()
            with c5:
                if st.button("Admin Portal", key="nav_admin_v", type="secondary", use_container_width=True):
                    st.switch_page("pages/admin_dashboard.py")

    st.markdown('<div class="nav-divider"></div>', unsafe_allow_html=True)


def render_welcome_section() -> None:
    """Render the welcome hero section for farmers and primary action buttons."""
    left_col, right_col = st.columns([1.7, 1.0], gap="large", vertical_alignment="center")

    with left_col:
        st.markdown(
            """
<div class="hero-card">
    <span class="hero-pill">🌾 Welcome, Farmers</span>
    <h1 class="hero-title">Healthy Soil, Better Harvests.</h1>
    <p class="hero-text">
        Welcome to <strong>SoilCare Portal</strong> — your simple online gateway to
        schedule soil sample testing at certified labs and view easy-to-understand
        nutrient reports for your farmland. Make confident fertilizer decisions
        before every sowing season.
    </p>
</div>
            """,
            unsafe_allow_html=True,
        )

        # Primary Call-to-Action Buttons
        btn_col1, btn_col2 = st.columns(2, gap="medium")
        with btn_col1:
            if st.button(
                "📅 Book Soil Testing Appointment",
                key="cta_book_appointment",
                type="primary",
                use_container_width=True,
            ):
                if auth.is_farmer_logged_in():
                    st.switch_page("pages/book_appointment.py")
                elif auth.is_admin_logged_in():
                    st.switch_page("pages/manage_appointments.py")
                else:
                    st.session_state["post_login_target"] = "pages/book_appointment.py"
                    st.session_state["home_auth_panel"] = "farmer_login"
                    st.rerun()

        with btn_col2:
            if st.button(
                "📄 View Soil Test Reports",
                key="cta_view_reports",
                type="secondary",
                use_container_width=True,
            ):
                if auth.is_farmer_logged_in():
                    st.switch_page("pages/my_reports.py")
                elif auth.is_admin_logged_in():
                    st.switch_page("pages/upload_reports.py")
                else:
                    st.session_state["post_login_target"] = "pages/my_reports.py"
                    st.session_state["home_auth_panel"] = "farmer_login"
                    st.rerun()

        # Visible Farmer Login & Register buttons on the homepage for visitors
        if not auth.is_farmer_logged_in() and not auth.is_admin_logged_in():
            auth_b1, auth_b2 = st.columns(2, gap="medium")
            with auth_b1:
                if st.button(
                    "🔑 Farmer Login",
                    key="hero_farmer_login",
                    type="secondary",
                    use_container_width=True,
                ):
                    st.session_state["post_login_target"] = "pages/farmer_dashboard.py"
                    st.session_state["home_auth_panel"] = "farmer_login"
                    st.rerun()
            with auth_b2:
                if st.button(
                    "📝 Register as Farmer",
                    key="hero_farmer_register",
                    type="secondary",
                    use_container_width=True,
                ):
                    st.session_state["post_login_target"] = "pages/farmer_dashboard.py"
                    st.session_state["home_auth_panel"] = "farmer_register"
                    st.rerun()

    with right_col:
        st.markdown(
            """
<div class="highlight-panel">
    <h4>🌿 How SoilCare Helps You</h4>
    <div class="highlight-item">
        <span>✅</span>
        <span><strong>Easy Lab Booking:</strong> Pick a date and nearest testing center in minutes.</span>
    </div>
    <div class="highlight-item">
        <span>🧪</span>
        <span><strong>Complete Nutrient Check:</strong> Test pH, Nitrogen (N), Phosphorus (P), Potassium (K), and organic carbon.</span>
    </div>
    <div class="highlight-item">
        <span>📱</span>
        <span><strong>Instant Digital Reports:</strong> Access your farm soil reports anytime using your sample or farmer ID.</span>
    </div>
    <div class="highlight-item">
        <span>💰</span>
        <span><strong>Smart Fertilizer Advice:</strong> Avoid spending extra on nutrients your soil already has.</span>
    </div>
</div>
            """,
            unsafe_allow_html=True,
        )


def render_farmer_access_section() -> None:
    """Render active session summary or interactive Farmer Login & Registration forms."""
    st.markdown("<br>", unsafe_allow_html=True)

    if auth.is_farmer_logged_in():
        farmer_name = html.escape(str(st.session_state.get("user_name", "Farmer")))
        farmer_code = html.escape(str(st.session_state.get("farmer_code", "")))
        st.markdown(
            f"""
<div class="info-card" style="background-color:#ECFDF5;border:1.5px solid #86EFAC;">
    <h3 style="color:#14532D;margin:0 0 0.35rem 0;">🌾 Signed in as {farmer_name} ({farmer_code})</h3>
    <p style="color:#374151;margin:0;font-size:0.95rem;">
        Your Farmer workspace is ready. Book a new soil test, track your sample status, or download reports.
    </p>
</div>
            """,
            unsafe_allow_html=True,
        )
        c1, c2, c3, c4 = st.columns(4, gap="small")
        with c1:
            if st.button("📊 Farmer Dashboard", type="primary", use_container_width=True):
                st.switch_page("pages/farmer_dashboard.py")
        with c2:
            if st.button("🔍 My Appointments", type="secondary", use_container_width=True):
                st.switch_page("pages/my_appointments.py")
        with c3:
            if st.button("📄 My Soil Reports", type="secondary", use_container_width=True):
                st.switch_page("pages/my_reports.py")
        with c4:
            if st.button("🚪 Logout", key="home_logout_farmer", type="secondary", use_container_width=True):
                auth.logout_user()
                st.rerun()
        return

    if auth.is_admin_logged_in():
        admin_name = html.escape(str(st.session_state.get("user_name", "Administrator")))
        admin_user = html.escape(str(st.session_state.get("admin_username", "")))
        st.markdown(
            f"""
<div class="info-card" style="background-color:#ECFDF5;border:1.5px solid #86EFAC;">
    <h3 style="color:#14532D;margin:0 0 0.35rem 0;">🛡️ Signed in as Administrator: {admin_name} (@{admin_user})</h3>
    <p style="color:#374151;margin:0;font-size:0.95rem;">
        Manage farmer appointments, update soil sample testing progress, and publish PDF lab reports.
    </p>
</div>
            """,
            unsafe_allow_html=True,
        )
        a1, a2, a3, a4 = st.columns(4, gap="small")
        with a1:
            if st.button("🛡️ Admin Dashboard", type="primary", use_container_width=True):
                st.switch_page("pages/admin_dashboard.py")
        with a2:
            if st.button("📋 Manage Appointments", type="secondary", use_container_width=True):
                st.switch_page("pages/manage_appointments.py")
        with a3:
            if st.button("📤 Upload Reports", type="secondary", use_container_width=True):
                st.switch_page("pages/upload_reports.py")
        with a4:
            if st.button("🚪 Logout", key="home_logout_admin", type="secondary", use_container_width=True):
                auth.logout_user()
                st.rerun()
        return

    # Public visitor: show interactive Farmer Login & Registration panel
    active_panel = st.session_state.get("home_auth_panel") or "farmer_login"
    target = st.session_state.get("post_login_target") or "pages/farmer_dashboard.py"

    st.markdown(
        """
<div id="farmer-account-portal" class="section-header" style="margin-top:1.75rem;margin-bottom:1rem;">
    <span class="section-tag">Farmer Account Access</span>
    <h2 class="section-title">Farmer Login &amp; Registration</h2>
    <p class="section-subtitle">
        Sign in with your registered email or mobile number, or create a free SoilCare account in under a minute.
    </p>
</div>
        """,
        unsafe_allow_html=True,
    )

    if st.session_state.get("home_auth_panel") and target != "pages/farmer_dashboard.py":
        target_label = (
            "Appointment Booking"
            if target == "pages/book_appointment.py"
            else "Soil Test Reports"
        )
        st.info(f"🌾 Please log in or register below to continue to **{target_label}**.")

    sw_c1, sw_c2, _ = st.columns([1, 1, 2])
    with sw_c1:
        if st.button(
            "🔑 Farmer Login",
            key="switch_to_login",
            type="primary" if active_panel == "farmer_login" else "secondary",
            use_container_width=True,
        ):
            st.session_state["home_auth_panel"] = "farmer_login"
            st.rerun()
    with sw_c2:
        if st.button(
            "📝 New Farmer Registration",
            key="switch_to_register",
            type="primary" if active_panel == "farmer_register" else "secondary",
            use_container_width=True,
        ):
            st.session_state["home_auth_panel"] = "farmer_register"
            st.rerun()

    if active_panel == "farmer_login":
        with st.form("home_farmer_login_form"):
            st.markdown("#### Sign In to Your Farmer Account")
            l_c1, l_c2 = st.columns(2)
            with l_c1:
                login_id = st.text_input(
                    "Email or 10-Digit Mobile Number *",
                    placeholder="farmer@example.com or 9876543210",
                )
            with l_c2:
                login_pw = st.text_input("Password *", type="password")

            login_submit = st.form_submit_button(
                "🔓 Login to SoilCare Portal",
                type="primary",
                use_container_width=True,
            )
            if login_submit:
                ok, msg, farmer = auth.authenticate_farmer(login_id, login_pw)
                if ok and farmer is not None:
                    auth.login_farmer_session(farmer)
                    st.session_state["pending_redirect"] = target
                    st.session_state["post_login_target"] = None
                    st.rerun()
                else:
                    st.error(f"❌ {msg}")
    else:
        with st.form("home_farmer_register_form"):
            st.markdown("#### Create a New Farmer Account")
            r1, r2 = st.columns(2, gap="medium")
            with r1:
                reg_name = st.text_input("Full Name *", placeholder="e.g., Ramesh Kumar")
                reg_email = st.text_input("Email Address *", placeholder="ramesh@example.com")
                reg_password = st.text_input(
                    "Password (min 8 chars, letter + number) *", type="password"
                )
                reg_village = st.text_input("Village *", placeholder="e.g., Rampur")
            with r2:
                reg_mobile = st.text_input("Mobile Number (10 digits) *", placeholder="9876543210")
                reg_district = st.text_input("District *", placeholder="e.g., Karnal")
                reg_confirm = st.text_input("Confirm Password *", type="password")
                reg_state = st.text_input("State *", placeholder="e.g., Haryana")

            reg_submit = st.form_submit_button(
                "✅ Register & Continue",
                type="primary",
                use_container_width=True,
            )
            if reg_submit:
                ok, msg, farmer = auth.register_farmer(
                    full_name=reg_name,
                    mobile=reg_mobile,
                    email=reg_email,
                    password=reg_password,
                    confirm_password=reg_confirm,
                    village=reg_village,
                    district=reg_district,
                    state=reg_state,
                )
                if ok and farmer is not None:
                    auth.login_farmer_session(farmer)
                    st.session_state["pending_redirect"] = target
                    st.session_state["post_login_target"] = None
                    st.success(f"✅ {msg}")
                    st.rerun()
                else:
                    st.error(f"❌ {msg}")


def render_how_it_works() -> None:
    """Render a simple 3-step overview for first-time visitors."""
    st.markdown(
        """
<div class="section-header">
    <span class="section-tag">Simple Process</span>
    <h2 class="section-title">How It Works in 3 Easy Steps</h2>
    <p class="section-subtitle">
        Designed to be simple and accessible for every farmer.
    </p>
</div>
<div class="steps-grid">
    <div class="step-card">
        <div class="step-number">1</div>
        <h3 class="step-title">Book Appointment</h3>
        <p class="step-desc">Choose your preferred soil testing lab and date online.</p>
    </div>
    <div class="step-card">
        <div class="step-number">2</div>
        <h3 class="step-title">Submit Soil Sample</h3>
        <p class="step-desc">Bring a small soil sample from your field on the scheduled day.</p>
    </div>
    <div class="step-card">
        <div class="step-number">3</div>
        <h3 class="step-title">View Your Report</h3>
        <p class="step-desc">Check nutrient levels and crop-friendly recommendations online.</p>
    </div>
</div>
        """,
        unsafe_allow_html=True,
    )


def render_benefits_section() -> None:
    """Render the section explaining the benefits of soil testing."""
    st.markdown(
        """
<div id="benefits-of-soil-testing" class="section-header">
    <span class="section-tag">Why Test Your Soil?</span>
    <h2 class="section-title">Benefits of Soil Testing</h2>
    <p class="section-subtitle">
        Testing your soil before planting gives you clear answers about what your crops
        truly need to thrive.
    </p>
</div>
<div class="benefits-grid">
    <div class="benefit-card">
        <div class="benefit-icon">🌾</div>
        <h3 class="benefit-title">Higher Crop Yields</h3>
        <p class="benefit-desc">
            Spot missing nutrients early so your crops receive balanced nutrition for
            healthier growth and stronger harvests.
        </p>
    </div>
    <div class="benefit-card">
        <div class="benefit-icon">💸</div>
        <h3 class="benefit-title">Save on Fertilizer Costs</h3>
        <p class="benefit-desc">
            Stop guessing fertilizer amounts. Buy and apply only the nutrients your
            field actually lacks.
        </p>
    </div>
    <div class="benefit-card">
        <div class="benefit-icon">⚖️</div>
        <h3 class="benefit-title">Understand Soil pH</h3>
        <p class="benefit-desc">
            Learn whether your soil is too acidic or alkaline and get simple guidance
            to restore ideal growing conditions.
        </p>
    </div>
    <div class="benefit-card">
        <div class="benefit-icon">🌍</div>
        <h3 class="benefit-title">Protect Soil &amp; Water</h3>
        <p class="benefit-desc">
            Prevent chemical overuse and nutrient runoff, keeping your farmland fertile
            and sustainable for future seasons.
        </p>
    </div>
</div>
        """,
        unsafe_allow_html=True,
    )


def render_contact_section() -> None:
    """Render farmer helpline and laboratory contact information."""
    st.markdown(
        """
<div class="section-header">
    <span class="section-tag">Support &amp; Helpdesk</span>
    <h2 class="section-title">Contact SoilCare Support</h2>
    <p class="section-subtitle">
        Need help booking an appointment or collecting your soil sample? Reach our farmer support team.
    </p>
</div>
<div class="contact-grid">
    <div class="contact-card">
        <h4>📞 Farmer Helpline</h4>
        <p>Toll-Free Support: <strong>1800-180-1551</strong><br>Monday to Saturday, 9:00 AM – 5:30 PM</p>
    </div>
    <div class="contact-card">
        <h4>📧 Email Support</h4>
        <p>General &amp; Lab Queries:<br><strong>support@soilcareportal.org</strong></p>
    </div>
    <div class="contact-card">
        <h4>🏛️ Regional Testing Hub</h4>
        <p>District Soil Health &amp; Agronomy Center<br>Krishi Bhavan Campus, Agri Block</p>
    </div>
</div>
        """,
        unsafe_allow_html=True,
    )


def render_footer() -> None:
    """Render a clean footer at the bottom of the homepage."""
    st.markdown(
        """
<div class="portal-footer">
    <strong>🌱 SoilCare Portal</strong> &middot; Empowering Farmers with Accessible Soil Health Insights
</div>
        """,
        unsafe_allow_html=True,
    )


def render_homepage() -> None:
    """Render the complete SoilCare Portal homepage."""
    render_navbar()
    render_welcome_section()
    render_farmer_access_section()
    render_how_it_works()
    render_benefits_section()
    render_contact_section()
    render_footer()


# -----------------------------------------------------------------------------
# 3. Role-Based Navigation Router
# -----------------------------------------------------------------------------
def main() -> None:
    ui_theme.apply_custom_styles()
    ui_theme.render_sidebar_account()

    home_page = st.Page(
        render_homepage,
        title="Home",
        icon="🌱",
        url_path="home",
        default=True,
    )
    farmer_dashboard_page = st.Page(
        "pages/farmer_dashboard.py",
        title="Farmer Dashboard",
        icon="📊",
    )
    book_appointment_page = st.Page(
        "pages/book_appointment.py",
        title="Book Appointment",
        icon="📅",
    )
    my_appointments_page = st.Page(
        "pages/my_appointments.py",
        title="My Appointments",
        icon="🔍",
    )
    my_reports_page = st.Page(
        "pages/my_reports.py",
        title="My Soil Reports",
        icon="📄",
    )
    admin_dashboard_page = st.Page(
        "pages/admin_dashboard.py",
        title="Admin Dashboard" if auth.is_admin_logged_in() else "Admin Portal",
        icon="🛡️",
    )
    manage_appointments_page = st.Page(
        "pages/manage_appointments.py",
        title="Manage Appointments",
        icon="📋",
    )
    upload_reports_page = st.Page(
        "pages/upload_reports.py",
        title="Upload & Manage Reports",
        icon="📤",
    )

    if auth.is_admin_logged_in():
        pg = st.navigation(
            {
                "Portal": [home_page],
                "Administration": [
                    admin_dashboard_page,
                    manage_appointments_page,
                    upload_reports_page,
                ],
            }
        )
        allowed_paths = {
            "pages/admin_dashboard.py",
            "pages/manage_appointments.py",
            "pages/upload_reports.py",
        }
    elif auth.is_farmer_logged_in():
        pg = st.navigation(
            {
                "Portal": [home_page],
                "Farmer Workspace": [
                    farmer_dashboard_page,
                    book_appointment_page,
                    my_appointments_page,
                    my_reports_page,
                ],
            }
        )
        allowed_paths = {
            "pages/farmer_dashboard.py",
            "pages/book_appointment.py",
            "pages/my_appointments.py",
            "pages/my_reports.py",
        }
    else:
        pg = st.navigation(
            {
                "Portal": [home_page],
                "Staff Access": [admin_dashboard_page],
            }
        )
        allowed_paths = {"pages/admin_dashboard.py"}

    pending = st.session_state.pop("pending_redirect", None)
    if pending == "HOME":
        st.switch_page(home_page)
    elif pending and pending in allowed_paths:
        st.switch_page(pending)

    pg.run()


if __name__ == "__main__":
    main()
