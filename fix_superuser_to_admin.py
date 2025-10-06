#!/usr/bin/env python3
"""
Quick script to fix existing superusers by changing their role to 'admin'
This fixes the view-only access issue for users created with 'createsuperuser'
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

from monitoring.models import User

def fix_superusers_to_admin():
    """Fix existing superusers by setting their role to admin"""
    print("🔧 ActMon Superuser Role Fix Tool")
    print("=" * 40)
    
    # Find superusers with viewer role
    superusers_to_fix = User.objects.filter(
        is_superuser=True,
        role='viewer'
    )
    
    if not superusers_to_fix.exists():
        print("✅ No superusers need fixing!")
        print("   All superusers already have proper roles.")
        return
    
    print(f"📋 Found {superusers_to_fix.count()} superuser(s) that need fixing:")
    print()
    
    for user in superusers_to_fix:
        print(f"👤 User: {user.username}")
        print(f"   Current role: {user.get_role_display()}")
        print(f"   Email: {user.email}")
        print(f"   Django Superuser: {user.is_superuser}")
        print(f"   Django Staff: {user.is_staff}")
        print()
    
    # Ask for confirmation
    response = input("Do you want to fix these users? (y/N): ").strip().lower()
    if response != 'y':
        print("❌ Operation cancelled.")
        return
    
    print("\n🔧 Fixing superuser roles...")
    
    # Fix each superuser
    for user in superusers_to_fix:
        old_role = user.role
        user.role = 'admin'
        user.save()
        
        print(f"   ✅ {user.username}: {old_role} → admin")
    
    print("\n✅ Role fixing completed!")
    
    # Show final status
    print("\n📊 Final User Status:")
    print("-" * 30)
    
    all_users = User.objects.all().order_by('role', 'username')
    for user in all_users:
        role_display = user.get_role_display()
        superuser_status = " (Superuser)" if user.is_superuser else ""
        staff_status = " (Staff)" if user.is_staff else ""
        active_status = " [Active]" if user.is_active else " [Inactive]"
        
        print(f"   {user.username}: {role_display}{superuser_status}{staff_status}{active_status}")
    
    print(f"\n🎉 Superusers are now ready with full admin rights!")
    print(f"   You can now:")
    print(f"   - Add database servers")
    print(f"   - Manage users")
    print(f"   - Access all features")

def main():
    """Main function"""
    try:
        fix_superusers_to_admin()
    except KeyboardInterrupt:
        print(f"\n\n❌ Operation cancelled by user.")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
