# ActMon - Enterprise Multi-Database Monitoring System

A comprehensive enterprise monitoring system built with Django and PostgreSQL, featuring **multi-database support**, role-based access control, real-time system monitoring, machine learning analytics, and intelligent alert management.

## 🚀 **NEW: Multi-Database Support**
**Monitor multiple database types from a single dashboard:**
- ✅ **Microsoft SQL Server** (Full featured)
- ✅ **MySQL** (New)
- ✅ **PostgreSQL** (New) 
- ✅ **MongoDB** (New)

## Features

### Core Features
- **Role-Based Access Control**: Four user roles (Admin, Manager, Operator, Viewer)
- **Real-time System Metrics**: CPU, Memory, Disk usage monitoring  
- **Alert Management**: Create, view, and acknowledge system alerts
- **User Activity Tracking**: Complete audit trail of user actions
- **Dashboard Analytics**: Comprehensive system health overview

### Security Features
- **Secure Authentication**: Custom user model with enhanced security
- **Session Management**: Automatic session tracking and timeout
- **Activity Logging**: Complete user action audit trail
- **Role-based Permissions**: Granular access control

## Technology Stack

- **Backend**: Django 5.0.2
- **Database**: PostgreSQL 17
- **Frontend**: Bootstrap 5, HTML5, CSS3, JavaScript
- **Styling**: Crispy Forms with Bootstrap5
- **System Monitoring**: psutil for system metrics

## Installation & Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Database Setup
```bash
# Create and apply migrations
python manage.py makemigrations
python manage.py migrate
```

### 3. Create Superuser
```bash
python manage.py createsuperuser --username admin --email admin@example.com
```

### 4. Populate Sample Data
```bash
python manage.py populate_sample_data
```

### 5. Start Server
```bash
python manage.py runserver
```

## User Accounts

### Default Admin
- **Username**: admin
- **Password**: [Set during creation]

### Sample Users (Password: password123)
- **manager1**: Manager role - IT Operations
- **operator1**: Operator role - Network Operations  
- **operator2**: Operator role - System Administration
- **viewer1**: Viewer role - Reporting
- **viewer2**: Viewer role - Business Intelligence

## User Roles & Permissions

| Feature | Admin | Manager | Operator | Viewer |
|---------|-------|---------|----------|--------|
| View Dashboard | ✅ | ✅ | ✅ | ✅ |
| View Alerts | ✅ | ✅ | ✅ | ✅ |
| Acknowledge Alerts | ✅ | ✅ | ✅ | ❌ |
| User Management | ✅ | ✅ | ❌ | ❌ |
| Admin Panel | ✅ | ❌ | ❌ | ❌ |

## Database Configuration

The application uses PostgreSQL with the following default settings:
- **Database**: actmon_db
- **User**: postgres  
- **Password**: root
- **Host**: localhost
- **Port**: 5432

## Project Structure

```
ActMon/
├── ActMon/                 # Django project settings
├── monitoring/             # Main application
├── templates/              # HTML templates
├── static/                 # CSS, JS files
├── requirements.txt        # Dependencies
└── manage.py              # Django management
```

## Access the Application

After starting the server, visit: `http://127.0.0.1:8000`

## Key URLs

- **Login**: `/login/`
- **Dashboard**: `/dashboard/`
- **User Management**: `/users/` (Manager+ access)
- **Alerts**: `/alerts/`
- **Admin Panel**: `/admin/` (Admin access)

---

**ActMon** - Professional Enterprise Monitoring Solution 