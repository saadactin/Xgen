# ActMon Admin User Setup Guide

This guide explains how to create admin users with proper permissions and fix the common "view-only access" issue.

## 🚨 The Problem

When you create a user with Django's `createsuperuser` command, it only sets:
- `is_superuser = True` 
- `is_staff = True`

But it **does NOT** set the custom `role` field, which defaults to `'viewer'`. This results in:
- ✅ Django admin access (because `is_staff=True`)
- ❌ Limited application permissions (because `role='viewer'`)
- ❌ Cannot add database servers
- ❌ Cannot manage users
- ❌ Cannot access advanced features

## 🛠️ Solutions

### Option 1: Django Management Command (Recommended)

Use the built-in Django management command:

```bash
# Interactive mode (recommended)
python manage.py create_admin_user

# Command line mode
python manage.py create_admin_user --username admin --email admin@example.com --password yourpassword

# List existing users
python manage.py create_admin_user --list-users

# Fix existing user roles
python manage.py create_admin_user --fix-existing
```

### Option 2: Standalone Python Script

Run the standalone script:

```bash
python create_admin_user.py
```

### Option 3: Windows Batch Script

Double-click `create_admin_user.bat` or run:

```cmd
create_admin_user.bat
```

## 🔧 What These Tools Do

### 1. Create Admin User
- Creates user with `role='admin'`
- Sets `is_superuser=True`
- Sets `is_staff=True`
- Sets `is_active=True`
- Ensures proper permissions

### 2. Fix Existing User Roles
- Finds users with `is_superuser=True` but `role='viewer'`
- Updates them to `role='admin'`
- Finds users with `is_staff=True` but `role='viewer'`
- Updates them to `role='database_admin'`

### 3. Verify Permissions
- Checks `has_admin_access()`
- Checks `has_database_admin_access()`
- Checks `has_manager_access()`
- Checks `can_view_monitoring()`

## 📋 User Roles and Permissions

| Role | Django Superuser | Django Staff | Application Permissions |
|------|------------------|--------------|-------------------------|
| `admin` | ✅ | ✅ | Full system access |
| `database_admin` | ❌ | ✅ | Database management |
| `manager` | ❌ | ❌ | User management |
| `operator` | ❌ | ❌ | Alert management |
| `viewer` | ❌ | ❌ | View only |

## 🚀 Quick Start

### Step 1: Fix Existing Users (if any)
```bash
python manage.py create_admin_user --fix-existing
```

### Step 2: Create New Admin User
```bash
python manage.py create_admin_user
```

### Step 3: Verify Access
- Log in with your new admin account
- Check if you can access `/admin/`
- Try to add a database server
- Verify user management access

## 🔍 Troubleshooting

### Issue: "Permission denied" errors
**Solution**: Run the role fixing command:
```bash
python manage.py create_admin_user --fix-existing
```

### Issue: User exists but can't access features
**Solution**: Check the user's role:
```bash
python manage.py create_admin_user --list-users
```

### Issue: Django admin works but app features don't
**Solution**: This is exactly the problem this guide solves. The user has Django permissions but not application permissions.

## 📝 Example Session

```bash
$ python manage.py create_admin_user

🚀 ActMon Admin User Creation Tool
==================================================

📋 Current Users:
   admin: Viewer (Superuser) (Staff) [Active]

🔧 Do you want to fix roles for existing users?
   This will ensure superusers have 'admin' role and staff users have 'database_admin' role.
   Fix existing user roles? (y/N): y

🔧 Fixing existing user roles...
   Found 1 user(s) that need role fixing:
   ✅ admin: viewer → admin (Superuser)
   Role fixing completed!

👤 Create new admin user?
   Create new admin user? (y/N): n

📋 Final User Status:
   admin: System Administrator (Superuser) (Staff) [Active]

✅ Admin user setup completed!
   You can now run server addition scripts or access the admin panel.
```

## 🎯 Next Steps

After creating an admin user:

1. **Test Login**: Log in with your new admin account
2. **Access Admin Panel**: Visit `/admin/` to verify Django admin access
3. **Add Database Servers**: Use server addition scripts
4. **Manage Users**: Access user management features
5. **Configure System**: Set up monitoring and alerts

## 🔒 Security Notes

- **Never** use `--password` in production scripts
- **Always** use strong passwords
- **Consider** using environment variables for sensitive data
- **Regularly** review user permissions
- **Monitor** user activity logs

## 📚 Related Commands

```bash
# Create superuser (Django only - limited permissions)
python manage.py createsuperuser

# Populate sample data
python manage.py populate_sample_data

# Setup database types
python manage.py setup_database_types

# Run server
python manage.py runserver
```

## 🆘 Need Help?

If you encounter issues:

1. Check the user list: `python manage.py create_admin_user --list-users`
2. Fix existing roles: `python manage.py create_admin_user --fix-existing`
3. Check Django logs in `logs/actmon.log`
4. Verify database migrations: `python manage.py showmigrations`

---

**Remember**: The key is ensuring both Django permissions (`is_superuser`, `is_staff`) AND application permissions (`role`) are set correctly!
