# 🌱 SoilCare – Soil Testing Appointment & Report Access Portal

A web-based soil testing portal that helps farmers book soil testing appointments and securely access their digital soil test reports.

## 🚀 Live Demo

https://devkahdevu-soil-testing-portal-app-ln0jlf.streamlit.app/

## ✨ Features

### 👨‍🌾 Farmer Portal
- Farmer registration and login
- Book soil testing appointments
- Track appointment status
- View and download soil test reports

### 🛡️ Admin Portal
- Secure administrator login
- Manage farmer appointments
- Approve or update appointment status
- Upload soil test reports in PDF format
- Publish reports for farmers

## 🛠️ Technologies Used
- Python
- Streamlit
- SQLite
- Pandas
- HTML and CSS

## 📁 Project Structure

```text
soil-testing-portal/
├── app.py
├── auth.py
├── database.py
├── ui_theme.py
├── requirements.txt
├── .streamlit/
└── pages/
    ├── admin_dashboard.py
    ├── book_appointment.py
    ├── farmer_dashboard.py
    ├── manage_appointments.py
    ├── my_appointments.py
    ├── my_reports.py
    └── upload_reports.py
```

## ⚙️ Run Locally

1. Clone the repository:

```bash
git clone https://github.com/devkahdevu/soil-testing-portal.git
```

2. Open the project folder:

```bash
cd soil-testing-portal
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Start the application:

```bash
streamlit run app.py
```

## 🔐 Security Note

Farmer account data, database files, uploaded reports, and secret credentials are excluded from the public repository.

## 👩‍💻 Developer

**Devika Devaraj**

GitHub: [@devkahdevu](https://github.com/devkahdevu)
