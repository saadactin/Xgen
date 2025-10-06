from django.core.management.base import BaseCommand
from database_monitoring.models import DatabaseType

class Command(BaseCommand):
    help = 'Create initial database types for monitoring'

    def handle(self, *args, **options):
        database_types = [
            {
                'name': 'sqlserver',
                'display_name': 'Microsoft SQL Server',
                'version': '2019',
                'driver_class': 'pyodbc.connect',
                'default_port': 1433,
            },
            {
                'name': 'mysql',
                'display_name': 'MySQL',
                'version': '8.0',
                'driver_class': 'mysql.connector.connect',
                'default_port': 3306,
            },
            {
                'name': 'postgresql',
                'display_name': 'PostgreSQL',
                'version': '13',
                'driver_class': 'psycopg2.connect',
                'default_port': 5432,
            },
            {
                'name': 'oracle',
                'display_name': 'Oracle Database',
                'version': '19c',
                'driver_class': 'cx_Oracle.connect',
                'default_port': 1521,
            },
            {
                'name': 'mongodb',
                'display_name': 'MongoDB',
                'version': '5.0',
                'driver_class': 'pymongo.MongoClient',
                'default_port': 27017,
            },
        ]

        created_count = 0
        for db_type_data in database_types:
            db_type, created = DatabaseType.objects.get_or_create(
                name=db_type_data['name'],
                defaults=db_type_data
            )
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Created database type: {db_type.display_name}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Database type already exists: {db_type.display_name}')
                )

        self.stdout.write(
            self.style.SUCCESS(f'Successfully created {created_count} database types')
        ) 