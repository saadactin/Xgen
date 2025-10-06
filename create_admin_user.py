#!/usr/bin/env python3
"""
Script to create an admin user with proper admin rights for ActMon
This script ensures both Django superuser permissions and custom role field are set correctly.
"""

import os
import sys
import django
import getpass

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from django.contrib.auth import get_user_model
from django.db import models
from monitoring.models import User

def create_admin_user():
    """Create an admin user with proper permissions"""
    print("🚀 ActMon Admin User Creation Tool")
    print("=" * 50)
    
    # Check if admin user already exists
    existing_admin = User.objects.filter(role='admin').first()
    if existing_admin:
        print(f"⚠️  Admin user already exists: {existing_admin.username}")
        response = input("Do you want to create another admin user? (y/N): ").strip().lower()
        if response != 'y':
            print("❌ Admin user creation cancelled.")
            return
    
    print("\n📝 Please provide admin user details:")
    
    # Get username
    while True:
        username = input("Username: ").strip()
        if not username:
            print("❌ Username is required!")
            continue
        
        if User.objects.filter(username=username).exists():
            print(f"❌ Username '{username}' already exists!")
            continue
        break
    
    # Get email
    while True:
        email = input("Email: ").strip()
        if not email:
            print("❌ Email is required!")
            continue
        
        if User.objects.filter(email=email).exists():
            print(f"❌ Email '{email}' already exists!")
            continue
        break
    
    # Get first and last name
    first_name = input("First Name (optional): ").strip()
    last_name = input("Last Name (optional): ").strip()
    
    # Get department
    department = input("Department (optional): ").strip()
    
    # Get phone number
    phone_number = input("Phone Number (optional): ").strip()
    
    # Get password
    while True:
        password = getpass.getpass("Password: ")
        if not password:
            print("❌ Password is required!")
            continue
        
        password_confirm = getpass.getpass("Confirm Password: ")
        if password != password_confirm:
            print("❌ Passwords do not match!")
            continue
        break
    
    print(f"\n🔧 Creating admin user '{username}'...")
    
    try:
        # Create the user with admin role
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            department=department,
            phone_number=phone_number,
            role='admin'  # Set role to admin
        )
        
        # Set Django superuser permissions
        user.is_superuser = True
        user.is_staff = True
        user.is_active = True
        user.save()
        
        print(f"✅ Admin user '{username}' created successfully!")
        print(f"   Role: {user.get_role_display()}")
        print(f"   Email: {user.email}")
        print(f"   Department: {user.department or 'Not specified'}")
        print(f"   Django Superuser: {user.is_superuser}")
        print(f"   Django Staff: {user.is_staff}")
        
        # Verify permissions
        print(f"\n🔍 Verifying permissions...")
        print(f"   Has admin access: {user.has_admin_access()}")
        print(f"   Has database admin access: {user.has_database_admin_access()}")
        print(f"   Has manager access: {user.has_manager_access()}")
        print(f"   Can view monitoring: {user.can_view_monitoring()}")
        
        print(f"\n🎉 User '{username}' is now ready with full admin rights!")
        print(f"   You can now log in and access all features.")
        
    except Exception as e:
        print(f"❌ Error creating admin user: {e}")
        return False
    
    return True

def list_existing_users():
    """List existing users and their roles"""
    print("\n📋 Current Users:")
    print("-" * 50)
    
    users = User.objects.all().order_by('role', 'username')
    
    if not users.exists():
        print("   No users found.")
        return
    
    for user in users:
        role_display = user.get_role_display()
        superuser_status = " (Superuser)" if user.is_superuser else ""
        staff_status = " (Staff)" if user.is_staff else ""
        active_status = " [Active]" if user.is_active else " [Inactive]"
        
        print(f"   {user.username}: {role_display}{superuser_status}{staff_status}{active_status}")

def fix_existing_user_roles():
    """Fix roles for existing users"""
    print("\n🔧 Fixing existing user roles...")
    
    users_to_fix = User.objects.filter(
        models.Q(is_superuser=True, role='viewer') |
        models.Q(is_staff=True, role='viewer')
    )
    
    if not users_to_fix.exists():
        print("   No users need role fixing.")
        return
    
    print(f"   Found {users_to_fix.count()} user(s) that need role fixing:")
    
    for user in users_to_fix:
        old_role = user.role
        if user.is_superuser:
            user.role = 'admin'
            print(f"   ✅ {user.username}: {old_role} → admin (Superuser)")
        elif user.is_staff:
            user.role = 'database_admin'
            print(f"   ✅ {user.username}: {old_role} → database_admin (Staff)")
        
        user.save()
    
    print("   Role fixing completed!")

def main():
    """Main function"""
    try:
        # Show current users
        list_existing_users()
        
        # Offer to fix existing user roles
        existing_users = User.objects.all()
        if existing_users.exists():
            print(f"\n🔧 Do you want to fix roles for existing users?")
            print(f"   This will ensure superusers have 'admin' role and staff users have 'database_admin' role.")
            fix_roles = input("   Fix existing user roles? (y/N): ").strip().lower()
            if fix_roles == 'y':
                fix_existing_user_roles()
        
        # Create new admin user
        print(f"\n👤 Create new admin user?")
        create_user = input("   Create new admin user? (y/N): ").strip().lower()
        if create_user == 'y':
            create_admin_user()
        
        # Show final user list
        print(f"\n📋 Final User Status:")
        list_existing_users()
        
        print(f"\n✅ Admin user setup completed!")
        print(f"   You can now run server addition scripts or access the admin panel.")
        
    except KeyboardInterrupt:
        print(f"\n\n❌ Operation cancelled by user.")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
