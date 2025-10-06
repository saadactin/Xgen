from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from monitoring.models import User
import getpass

class Command(BaseCommand):
    help = 'Create an admin user with proper admin rights for ActMon'

    def add_arguments(self, parser):
        parser.add_argument(
            '--username',
            type=str,
            help='Username for the admin user'
        )
        parser.add_argument(
            '--email',
            type=str,
            help='Email for the admin user'
        )
        parser.add_argument(
            '--password',
            type=str,
            help='Password for the admin user (not recommended for production)'
        )
        parser.add_argument(
            '--first-name',
            type=str,
            help='First name for the admin user'
        )
        parser.add_argument(
            '--last-name',
            type=str,
            help='Last name for the admin user'
        )
        parser.add_argument(
            '--department',
            type=str,
            help='Department for the admin user'
        )
        parser.add_argument(
            '--fix-existing',
            action='store_true',
            help='Fix roles for existing users'
        )
        parser.add_argument(
            '--list-users',
            action='store_true',
            help='List all existing users and their roles'
        )

    def handle(self, *args, **options):
        if options['list_users']:
            self.list_existing_users()
            return
        
        if options['fix_existing']:
            self.fix_existing_user_roles()
            return
        
        if options['username'] and options['email']:
            # Create user with command line arguments
            self.create_admin_user_from_args(options)
        else:
            # Interactive mode
            self.create_admin_user_interactive()

    def create_admin_user_interactive(self):
        """Create admin user interactively"""
        self.stdout.write("🚀 ActMon Admin User Creation Tool")
        self.stdout.write("=" * 50)
        
        # Check if admin user already exists
        existing_admin = User.objects.filter(role='admin').first()
        if existing_admin:
            self.stdout.write(f"⚠️  Admin user already exists: {existing_admin.username}")
            response = input("Do you want to create another admin user? (y/N): ").strip().lower()
            if response != 'y':
                self.stdout.write("❌ Admin user creation cancelled.")
                return
        
        self.stdout.write("\n📝 Please provide admin user details:")
        
        # Get username
        while True:
            username = input("Username: ").strip()
            if not username:
                self.stdout.write("❌ Username is required!")
                continue
            
            if User.objects.filter(username=username).exists():
                self.stdout.write(f"❌ Username '{username}' already exists!")
                continue
            break
        
        # Get email
        while True:
            email = input("Email: ").strip()
            if not email:
                self.stdout.write("❌ Email is required!")
                continue
            
            if User.objects.filter(email=email).exists():
                self.stdout.write(f"❌ Email '{email}' already exists!")
                continue
            break
        
        # Get first and last name
        first_name = input("First Name (optional): ").strip()
        last_name = input("Last Name (optional): ").strip()
        
        # Get department
        department = input("Department (optional): ").strip()
        
        # Get password
        while True:
            password = getpass.getpass("Password: ")
            if not password:
                self.stdout.write("❌ Password is required!")
                continue
            
            password_confirm = getpass.getpass("Confirm Password: ")
            if password != password_confirm:
                self.stdout.write("❌ Passwords do not match!")
                continue
            break
        
        self.create_admin_user(username, email, password, first_name, last_name, department)

    def create_admin_user_from_args(self, options):
        """Create admin user from command line arguments"""
        username = options['username']
        email = options['email']
        password = options['password']
        first_name = options['first_name'] or ''
        last_name = options['last_name'] or ''
        department = options['department'] or ''
        
        if not password:
            self.stdout.write("❌ Password is required! Use --password argument or run without arguments for interactive mode.")
            return
        
        if User.objects.filter(username=username).exists():
            self.stdout.write(f"❌ Username '{username}' already exists!")
            return
        
        if User.objects.filter(email=email).exists():
            self.stdout.write(f"❌ Email '{email}' already exists!")
            return
        
        self.create_admin_user(username, email, password, first_name, last_name, department)

    def create_admin_user(self, username, email, password, first_name, last_name, department):
        """Create the admin user with proper permissions"""
        self.stdout.write(f"\n🔧 Creating admin user '{username}'...")
        
        try:
            # Create the user with admin role
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                department=department,
                role='admin'  # Set role to admin
            )
            
            # Set Django superuser permissions
            user.is_superuser = True
            user.is_staff = True
            user.is_active = True
            user.save()
            
            self.stdout.write(
                self.style.SUCCESS(f"✅ Admin user '{username}' created successfully!")
            )
            self.stdout.write(f"   Role: {user.get_role_display()}")
            self.stdout.write(f"   Email: {user.email}")
            self.stdout.write(f"   Department: {user.department or 'Not specified'}")
            self.stdout.write(f"   Django Superuser: {user.is_superuser}")
            self.stdout.write(f"   Django Staff: {user.is_staff}")
            
            # Verify permissions
            self.stdout.write(f"\n🔍 Verifying permissions...")
            self.stdout.write(f"   Has admin access: {user.has_admin_access()}")
            self.stdout.write(f"   Has database admin access: {user.has_database_admin_access()}")
            self.stdout.write(f"   Has manager access: {user.has_manager_access()}")
            self.stdout.write(f"   Can view monitoring: {user.can_view_monitoring()}")
            
            self.stdout.write(f"\n🎉 User '{username}' is now ready with full admin rights!")
            self.stdout.write(f"   You can now log in and access all features.")
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"❌ Error creating admin user: {e}")
            )

    def list_existing_users(self):
        """List existing users and their roles"""
        self.stdout.write("\n📋 Current Users:")
        self.stdout.write("-" * 50)
        
        users = User.objects.all().order_by('role', 'username')
        
        if not users.exists():
            self.stdout.write("   No users found.")
            return
        
        for user in users:
            role_display = user.get_role_display()
            superuser_status = " (Superuser)" if user.is_superuser else ""
            staff_status = " (Staff)" if user.is_staff else ""
            active_status = " [Active]" if user.is_active else " [Inactive]"
            
            self.stdout.write(f"   {user.username}: {role_display}{superuser_status}{staff_status}{active_status}")

    def fix_existing_user_roles(self):
        """Fix roles for existing users"""
        self.stdout.write("\n🔧 Fixing existing user roles...")
        
        from django.db import models
        
        users_to_fix = User.objects.filter(
            models.Q(is_superuser=True, role='viewer') |
            models.Q(is_staff=True, role='viewer')
        )
        
        if not users_to_fix.exists():
            self.stdout.write("   No users need role fixing.")
            return
        
        self.stdout.write(f"   Found {users_to_fix.count()} user(s) that need role fixing:")
        
        for user in users_to_fix:
            old_role = user.role
            if user.is_superuser:
                user.role = 'admin'
                self.stdout.write(f"   ✅ {user.username}: {old_role} → admin (Superuser)")
            elif user.is_staff:
                user.role = 'database_admin'
                self.stdout.write(f"   ✅ {user.username}: {old_role} → database_admin (Staff)")
            
            user.save()
        
        self.stdout.write("   Role fixing completed!")
