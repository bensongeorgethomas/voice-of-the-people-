<p align="center">
  <img src="screenshots/home.png" alt="Voice of the People" width="600" />
</p>

<h1 align="center">Voice of the People</h1>

<p align="center">
  <strong>AI-powered civic engagement platform connecting citizens, municipal workers, and administrators for smarter city governance.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/Google%20Cloud-4285F4?style=for-the-badge&logo=googlecloud&logoColor=white" alt="GCP" />
  <img src="https://img.shields.io/badge/Terraform-7B42BC?style=for-the-badge&logo=terraform&logoColor=white" alt="Terraform" />
  <img src="https://img.shields.io/badge/Gemini%20AI-886FBF?style=for-the-badge&logo=googlegemini&logoColor=white" alt="Gemini AI" />
  <img src="https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white" alt="HTML5" />
  <img src="https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black" alt="JavaScript" />
</p>

---

## 📖 About

**Voice of the People** is a comprehensive civic engagement platform built for municipalities in Kerala, India. Citizens can report infrastructure issues (potholes, waste, broken streetlights), track resolution progress, and communicate directly with municipal authorities — all powered by AI-driven image analysis, multilingual chatbot support, and real-time geospatial mapping.

---

## ✨ Features

### 🏠 Citizen Portal
- One-click issue reporting with photo upload and GPS tagging
- Real-time complaint tracking with status timeline
- AI-powered civic chatbot for multilingual assistance
- User profile and history dashboard

### 🔧 Worker App
- Task assignment and management queue
- Attendance tracking with shift timer
- Interactive map view of assigned work areas
- Leave management and payment tracking

### 🏛️ Municipal Dashboard
- Centralized complaint management and assignment
- Workforce management with attendance monitoring
- Analytics and heatmap visualization of issue hotspots
- Fleet tracking with live map view

### 👤 Admin Panel
- User administration and role management
- System-wide analytics and reporting
- Field worker oversight
- City overview dashboard

### 🤖 Civic Intelligence (Vision Pipeline)
- AI-powered image analysis using **Google Gemini**
- **SightEngine** integration for detecting AI-generated / manipulated images
- Automated report categorization and severity scoring
- GCP Cloud Functions for serverless image processing
- Terraform-managed infrastructure

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | Python 3.12, FastAPI, SQLAlchemy, Uvicorn |
| **Database** | PostgreSQL (primary), SQLite (fallback) |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript |
| **AI / ML** | Google Gemini 2.5 Pro, Sarvam AI (translation) |
| **Image Auth** | SightEngine (AI-generated content detection) |
| **Cloud** | Google Cloud Platform (Cloud Functions, Cloud Storage, Cloud Vision) |
| **IaC** | Terraform |
| **Auth** | JWT (OAuth2 Password Bearer) |
| **Maps** | Leaflet.js |

---

## 🚀 Getting Started

### Prerequisites

- **Python 3.10+** installed
- **PostgreSQL** running locally (or SQLite will be used as fallback)
- **Git** installed
- A **Google Cloud** project with Vision API enabled (optional, for image analysis)

### 1. Clone the Repository

```bash
git clone https://github.com/bensongeorgethomas/voice-of-the-people-.git
cd voice-of-the-people-
```

### 2. Set Up Virtual Environment

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
cd backend
pip install -r requirements.txt
cd ..
```

### 4. Configure Environment Variables

```bash
# Copy the example env file and fill in your real values
cp .env.example backend/.env
```

Edit `backend/.env` with your actual API keys and secrets. See [`.env.example`](.env.example) for all required variables.

### 5. Initialize the Database

The database tables are auto-created on first run. Ensure PostgreSQL is running, or the app will fall back to SQLite.

### 6. Run the Application

```bash
# Option A: Use the start script (Windows)
start.bat

# Option B: Manual start
cd backend
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8003
```

Open your browser at **http://localhost:8003**

---

## 📁 Project Structure

```
voice-of-the-people/
├── index.html                    # Landing page (citizen entry point)
├── start.bat                     # One-click Windows launcher
├── .env.example                  # Environment variable template
├── .gitignore                    # Git exclusion rules
│
├── backend/                      # FastAPI backend
│   ├── main.py                   # App entry point & route registration
│   ├── auth.py                   # JWT authentication logic
│   ├── models.py                 # SQLAlchemy ORM models
│   ├── schemas.py                # Pydantic request/response schemas
│   ├── database.py               # DB engine & session config
│   ├── deps.py                   # Dependency injection helpers
│   ├── reports.py                # Report CRUD endpoints
│   ├── analytics.py              # Analytics & statistics endpoints
│   ├── messaging.py              # In-app messaging system
│   ├── intelligence.py           # AI analysis orchestration
│   ├── vision.py                 # Image processing & SightEngine
│   ├── ai_engine.py              # Gemini AI integration
│   ├── municipal_locations.py    # Kerala municipality geo-data
│   ├── requirements.txt          # Python dependencies
│   ├── .env.example              # Backend env template
│   └── README.md                 # Backend-specific docs
│
├── js/                           # Shared JavaScript modules
│   ├── api.js                    # Central API client
│   ├── auth_guard.js             # Route protection (citizens)
│   ├── admin_guard.js            # Route protection (admins)
│   ├── civic_chatbot.js          # AI chatbot widget
│   ├── messages.js               # Messaging UI logic
│   ├── municipalities.js         # Municipality selector data
│   └── kerala_municipal_centers.js # Geo-coordinates for Kerala
│
├── userreports/                  # Citizen-facing pages
│   ├── reportissue.html          # Submit a new report
│   ├── reporttracks.html         # Track report status
│   ├── userpage.html             # Citizen dashboard
│   ├── userprofile.html          # Profile management
│   ├── userlogin.html            # Citizen login
│   ├── usersignup.html           # Citizen registration
│   ├── map.html                  # Issue map view
│   ├── messages.html             # Citizen messaging
│   └── review.html               # Report review
│
├── worker_app/                   # Municipal worker interface
│   ├── task_list.html            # Assigned tasks
│   ├── task_detail.html          # Task details
│   ├── attendance.html           # Shift clock-in/out
│   ├── map.html                  # Work area map
│   ├── payment.html              # Salary tracking
│   ├── leave.html                # Leave requests
│   ├── worker_login.html         # Worker login
│   ├── worker_signup.html        # Worker registration
│   └── worker_profile.html       # Worker profile
│
├── municipal_dashboard/          # Municipal admin dashboard
│   ├── dashboard.html            # Overview & stats
│   ├── complaints.html           # Complaint management
│   ├── assign.html               # Task assignment
│   ├── workforce.html            # Worker management
│   ├── attendance.html           # Attendance monitor
│   ├── vision_upload.html        # AI image analysis
│   ├── heatmap.html              # Issue heatmap
│   ├── review.html               # Report review
│   └── login.html                # Municipal login
│
├── admin/                        # Super-admin panel
│   ├── analytics.html            # System-wide analytics
│   ├── complaints.html           # All complaints
│   ├── fieldworker.html          # Field worker mgmt
│   ├── fleet_map.html            # Fleet tracking
│   ├── livemap.html              # Live incident map
│   ├── cityoverview.html         # City overview
│   └── login.html                # Admin login
│
├── vision/                       # GCP Vision pipeline (Terraform)
│   ├── main.tf                   # Infrastructure definition
│   ├── variables.tf              # Terraform variables
│   ├── outputs.tf                # Terraform outputs
│   ├── terraform.tfvars.example  # Terraform var template
│   ├── function_source/          # Cloud Function code
│   │   ├── main.py               # Entry point
│   │   ├── civic_intelligence.py # AI analysis engine
│   │   ├── config.py             # Configuration
│   │   ├── prompt_templates.py   # Gemini prompt templates
│   │   └── requirements.txt      # Function dependencies
│   ├── DEPLOY.md                 # Deployment instructions
│   ├── README.md                 # Vision pipeline docs
│   └── TEST.md                   # Testing guide
│
├── ai/                           # Local AI modules
│   └── civic_intelligence.py     # Local Civic Intelligence engine
│
└── screenshots/                  # App screenshots for README
    ├── home.png
    ├── login.png
    ├── citizen.png
    ├── worker.png
    ├── admin.png
    ├── municipal.png
    └── chatbot.png
```

---

## 🔐 Security Notes

> **⚠️ Important:** This project uses sensitive API keys and credentials. Follow these practices:

1. **Never commit `.env` files** — They are excluded via `.gitignore`
2. **Use `.env.example`** as a template — Copy it to `.env` and fill in your real values
3. **Rotate secrets immediately** if accidentally exposed
4. **Terraform state files** (`terraform.tfstate`) contain infrastructure secrets and are excluded from version control
5. **GCP service account keys** should be stored securely and never committed
6. **JWT secret** (`VOICE_SECRET`) should be a strong, randomly generated string in production

### Environment Files Reference

| File | Purpose |
|---|---|
| `.env.example` (root) | Master template for all env vars |
| `backend/.env.example` | Backend-specific env template |
| `vision/.env.example` | Vision pipeline env template |
| `vision/terraform.tfvars.example` | Terraform variables template |

---

## 📸 Screenshots

<table>
  <tr>
    <td align="center"><strong>🏠 Home Page</strong></td>
    <td align="center"><strong>🔐 Login</strong></td>
  </tr>
  <tr>
    <td><img src="screenshots/home.png" width="400" /></td>
    <td><img src="screenshots/login.png" width="400" /></td>
  </tr>
  <tr>
    <td align="center"><strong>👤 Citizen Dashboard</strong></td>
    <td align="center"><strong>🔧 Worker App</strong></td>
  </tr>
  <tr>
    <td><img src="screenshots/citizen.png" width="400" /></td>
    <td><img src="screenshots/worker.png" width="400" /></td>
  </tr>
  <tr>
    <td align="center"><strong>🏛️ Municipal Dashboard</strong></td>
    <td align="center"><strong>👨‍💼 Admin Panel</strong></td>
  </tr>
  <tr>
    <td><img src="screenshots/municipal.png" width="400" /></td>
    <td><img src="screenshots/admin.png" width="400" /></td>
  </tr>
  <tr>
    <td align="center" colspan="2"><strong>🤖 AI Chatbot</strong></td>
  </tr>
  <tr>
    <td align="center" colspan="2"><img src="screenshots/chatbot.png" width="400" /></td>
  </tr>
</table>

---

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. **Fork** the repository
2. **Create** a feature branch: `git checkout -b feature/amazing-feature`
3. **Commit** your changes: `git commit -m "Add amazing feature"`
4. **Push** to the branch: `git push origin feature/amazing-feature`
5. **Open** a Pull Request

### Guidelines
- Follow existing code style and structure
- Never commit API keys, secrets, or credentials
- Test your changes locally before submitting
- Update documentation as needed

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

---

<p align="center">
  Made with ❤️ for smarter cities in Kerala, India
</p>
