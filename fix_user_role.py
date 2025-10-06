#!/usr/bin/env python3
"""
Quick script to fix user roles for server addition scripts
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from monitoring.models import User

def fix_user_roles():
    """Fix user roles for existing users"""
    print("🔧 Fixing user roles...")
    
    # Get all users
    users = User.objects.all()
    print(f"📋 Found {users.count()} user(s)")
    
    for user in users:
        print(f"👤 User: {user.username} (Current role: {user.role})")
        
        # If user is superuser but doesn't have admin role, fix it
        if user.is_superuser and user.role != 'admin':
            user.role = 'admin'
            user.save()
            print(f"   ✅ Updated {user.username} role to 'admin'")
        elif user.is_staff and user.role == 'viewer':
            # If user is staff but has viewer role, upgrade to database_admin
            user.role = 'database_admin'
            user.save()
            print(f"   ✅ Updated {user.username} role to 'database_admin'")
        else:
            print(f"   ℹ️  {user.username} role is already correct")
    
    # Check final status
    admin_users = User.objects.filter(role='admin')
    db_admin_users = User.objects.filter(role='database_admin')
    
    print(f"\n📊 Final Status:")
    print(f"   Admin users: {admin_users.count()}")
    print(f"   Database admin users: {db_admin_users.count()}")
    
    if admin_users.exists() or db_admin_users.exists():
        print(f"✅ Users are now ready for server addition!")
        print(f"\nYou can now run:")
        print(f"   python add_server_manually.py")
    else:
        print(f"❌ No admin or database_admin users found!")
        print(f"Please create a user with proper role manually.")

if __name__ == "__main__":
    fix_user_roles() 