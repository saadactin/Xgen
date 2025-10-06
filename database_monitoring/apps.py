from django.apps import AppConfig
import threading
import os

class DatabaseMonitoringConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'database_monitoring'
    
    def ready(self):
        """Start the central scheduler for all collections when the app is ready"""
        # Only start scheduler if not in management command
        import sys
        if 'runserver' in sys.argv or 'gunicorn' in sys.argv or 'uwsgi' in sys.argv:
            if os.environ.get('RUN_MAIN', None) != 'true':
                # Prevent double start with autoreload
                return
            def start_scheduler():
                from django.core.management import call_command
                try:
                    print("🚀 Starting ActMon central scheduler (all collections)...")
                    call_command('start_continuous_collections')
                except Exception as e:
                    print(f"[Scheduler] Failed to start continuous collections: {e}")
            t = threading.Thread(target=start_scheduler, daemon=True)
            t.start()
