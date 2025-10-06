#!/usr/bin/env python3
"""
Test script to verify offline UI resources are working properly.
"""
import os
import django
from django.conf import settings
from django.template.loader import render_to_string
from django.test import RequestFactory
from django.contrib.auth.models import AnonymousUser

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ActMon.settings')
django.setup()

def test_offline_resources():
    """Test offline resource availability and template rendering."""
    print("🧪 Testing Offline UI Resources...")
    print("=" * 50)
    
    # Check static files
    static_files_to_check = [
        'static/vendor/bootstrap/css/bootstrap.min.css',
        'static/vendor/fontawesome/css/all.min.css', 
        'static/vendor/chartjs/chart.min.js',
        'static/vendor/chartjs/chart-2.9.4.min.js',
        'static/js/jquery-3.6.0.min.js',
        'static/js/offline-handler.js',
        'static/css/offline-fallback.css'
    ]
    
    print("📁 Checking Static Files:")
    missing_files = []
    for file_path in static_files_to_check:
        if os.path.exists(file_path):
            size = os.path.getsize(file_path)
            print(f"  ✅ {file_path} ({size:,} bytes)")
        else:
            print(f"  ❌ {file_path} - MISSING")
            missing_files.append(file_path)
    
    # Check template files for external resources
    print("\n🔍 Checking Templates for External Resources:")
    template_files = []
    for root, dirs, files in os.walk('templates'):
        for file in files:
            if file.endswith('.html'):
                template_files.append(os.path.join(root, file))
    
    external_resources = []
    for template_file in template_files:
        try:
            with open(template_file, 'r', encoding='utf-8') as f:
                content = f.read()
                
            # Check for external CDN links without fallbacks
            lines = content.split('\n')
            for i, line in enumerate(lines, 1):
                if ('https://' in line and 
                    ('cdn.jsdelivr.net' in line or 'cdnjs.cloudflare.com' in line) and
                    'onerror' not in line and
                    'google' not in line.lower()):
                    external_resources.append(f"{template_file}:{i} - {line.strip()}")
        except Exception as e:
            print(f"  ⚠️ Error reading {template_file}: {e}")
    
    if external_resources:
        print("  ❌ Found templates with external resources without fallbacks:")
        for resource in external_resources:
            print(f"    {resource}")
    else:
        print("  ✅ All templates have proper offline fallbacks")
    
    # Test template rendering
    print("\n🎨 Testing Template Rendering:")
    factory = RequestFactory()
    request = factory.get('/')
    request.user = AnonymousUser()
    
    templates_to_test = [
        'base.html',
        'monitoring/dashboard.html', 
        'database_monitoring/dashboard.html'
    ]
    
    for template_name in templates_to_test:
        try:
            # Render with minimal context
            context = {
                'user': request.user,
                'request': request,
                'total_servers': 0,
                'online_servers': 0,
                'offline_servers': 0,
                'critical_alerts': 0,
                'servers': [],
                'recent_alerts': [],
                'server_status_data': '[]',
                'db_type_data': '[]',
                'performance_data': None
            }
            
            rendered = render_to_string(template_name, context, request)
            print(f"  ✅ {template_name} - Rendered successfully ({len(rendered):,} chars)")
            
        except Exception as e:
            print(f"  ❌ {template_name} - Rendering failed: {e}")
    
    # Summary
    print("\n📊 Summary:")
    print(f"  • Static files checked: {len(static_files_to_check)}")
    print(f"  • Missing files: {len(missing_files)}")
    print(f"  • Templates checked: {len(template_files)}")
    print(f"  • External resources without fallbacks: {len(external_resources)}")
    
    if missing_files or external_resources:
        print("\n⚠️  Issues found - offline UI may not work properly")
        return False
    else:
        print("\n✅ All offline UI resources are properly configured!")
        return True

if __name__ == '__main__':
    test_offline_resources() 