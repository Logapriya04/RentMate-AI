# RentMate AI

RentMate AI is a full-stack property and rental management web application designed to streamline workflows for both property owners and tenants, featuring dedicated dashboards, authentication, notifications, and AI-powered assistance.

## Key Features

- **Role-Based Dashboards:** Separate, tailored interfaces for **Owners** and **Tenants**.
- **Authentication:** Dedicated login flow and session handling.
- **AI Assistance:** Integrated AI module for rental support and insights.
- **Notifications:** Built-in notification handling across dashboards.
- **Modern UI & Animations:** Custom CSS styling and smooth interactive FX animations.
- **REST API Backend:** Fast, scalable backend powered by **FastAPI** (Python).

## Tech Stack

- **Backend:** Python, FastAPI
- **Frontend:** HTML5, CSS3, Vanilla JavaScript (ES6+)
- **Version Control:** Git & GitHub (`master` branch combines `backend` and `frontend`)

## Project Structure

```text
RentMate-AI/
├── backend/
│   └── app/
│       └── main.py              # FastAPI entry point
├── frontend/
│   ├── css/
│   │   ├── dashboard.css        # Dashboard layout & component styles
│   │   ├── fx.css               # Animation & visual effect styles
│   │   └── style.css            # Global styles
│   ├── js/
│   │   ├── ai.js                # AI assistant integration
│   │   ├── api.js               # Backend API client configuration
│   │   ├── auth.js              # Login & authentication logic
│   │   ├── fx.js                # Interactive FX scripts
│   │   ├── notifications.js     # Notification handling
│   │   ├── owner-dashboard.js   # Owner dashboard logic
│   │   └── tenant-dashboard.js  # Tenant dashboard logic
│   ├── index.html               # Landing page
│   ├── login.html               # Login page
│   ├── owner-dashboard.html     # Owner dashboard view
│   └── tenant-dashboard.html    # Tenant dashboard view
└── README.md
