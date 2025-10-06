from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from database_monitoring.models import DatabaseServer, DatabaseQuery, DatabaseInstance
import random
import hashlib

class Command(BaseCommand):
    help = 'Create sample database query data for testing Top Problem Categories'

    def add_arguments(self, parser):
        parser.add_argument(
            '--server-id',
            type=str,
            help='Generate data for specific server ID only',
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing query data before creating new samples',
        )

    def handle(self, *args, **options):
        server_id = options.get('server_id')
        clear_existing = options['clear']
        
        if server_id:
            try:
                servers = [DatabaseServer.objects.get(id=server_id)]
            except DatabaseServer.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'Server with ID {server_id} not found')
                )
                return
        else:
            servers = DatabaseServer.objects.filter(is_active=True)

        if not servers:
            self.stdout.write(
                self.style.ERROR('No active database servers found. Please add a server first.')
            )
            return

        if clear_existing:
            deleted_count = DatabaseQuery.objects.filter(server__in=servers).count()
            DatabaseQuery.objects.filter(server__in=servers).delete()
            self.stdout.write(f"🗑️  Cleared {deleted_count} existing query records")

        total_created = 0
        for server in servers:
            created_count = self.create_sample_queries(server)
            total_created += created_count
            self.stdout.write(
                self.style.SUCCESS(f'✓ Created {created_count} sample queries for {server.name}')
            )

        self.stdout.write(
            self.style.SUCCESS(f'\n🎯 Successfully created {total_created} total sample queries!')
        )
        self.stdout.write('You can now view the Top Problem Categories on the database monitoring dashboard.')

    def create_sample_queries(self, server):
        """Create realistic sample queries for different problem categories"""
        
        # Sample query templates for different categories
        cpu_hog_queries = [
            "SELECT c.CustomerID, c.CompanyName, COUNT(*) as OrderCount FROM Customers c INNER JOIN Orders o ON c.CustomerID = o.CustomerID WHERE YEAR(o.OrderDate) = 2023 GROUP BY c.CustomerID, c.CompanyName ORDER BY OrderCount DESC",
            "SELECT p.ProductName, SUM(od.Quantity * od.UnitPrice) as Revenue FROM Products p INNER JOIN [Order Details] od ON p.ProductID = od.ProductID INNER JOIN Orders o ON od.OrderID = o.OrderID WHERE o.OrderDate >= '2023-01-01' GROUP BY p.ProductName ORDER BY Revenue DESC"
        ]
        
        io_intensive_queries = [
            "INSERT INTO OrderArchive SELECT o.*, od.ProductID, od.UnitPrice, od.Quantity FROM Orders o INNER JOIN [Order Details] od ON o.OrderID = od.OrderID WHERE o.OrderDate < '2020-01-01'",
            "UPDATE Products SET UnitsInStock = UnitsInStock - 1 WHERE ProductID IN (SELECT ProductID FROM [Order Details] WHERE OrderID IN (SELECT OrderID FROM Orders WHERE OrderDate = GETDATE()))"
        ]
        
        frequent_queries = [
            "SELECT TOP 10 ProductName, UnitPrice FROM Products WHERE Discontinued = 0 ORDER BY UnitPrice DESC",
            "SELECT CustomerID, CompanyName FROM Customers WHERE City = 'London'"
        ]
        
        long_running_queries = [
            "EXEC sp_rebuild_all_indexes @database_name = 'Northwind'",
            "BACKUP DATABASE Northwind TO DISK = 'C:\\Backup\\Northwind_Full.bak' WITH COMPRESSION, CHECKSUM"
        ]
        
        applications = ['SSMS', 'MyApp.exe', 'ReportingService', 'ETL_Process', 'WebApplication']
        users = ['sa', 'reporting_user', 'app_user', 'etl_service', 'web_user']
        
        queries_created = 0
        current_time = timezone.now()
        
        # Create CPU Hogs (high CPU consumption)
        for i, query_text in enumerate(cpu_hog_queries):
            query_hash = hashlib.md5(query_text.encode()).hexdigest()[:16]
            
            DatabaseQuery.objects.create(
                server=server,
                query_hash=query_hash,
                query_text=query_text,
                execution_count=random.randint(15, 100),
                total_cpu_ms=random.randint(15000, 80000),  # High CPU
                avg_duration_ms=random.randint(2000, 8000),
                max_duration_ms=random.randint(5000, 15000),
                total_duration_ms=random.randint(20000, 100000),
                total_reads=random.randint(50000, 200000),
                total_writes=random.randint(1000, 10000),
                username=random.choice(users),
                application_name=random.choice(applications),
                host_name=f'WS-{random.randint(100, 999)}',
                first_execution=current_time - timedelta(hours=random.randint(1, 24)),
                last_execution=current_time - timedelta(minutes=random.randint(5, 120))
            )
            queries_created += 1
        
        # Create I/O Intensive queries (high reads/writes)
        for i, query_text in enumerate(io_intensive_queries):
            query_hash = hashlib.md5(query_text.encode()).hexdigest()[:16]
            
            DatabaseQuery.objects.create(
                server=server,
                query_hash=query_hash,
                query_text=query_text,
                execution_count=random.randint(5, 30),
                total_cpu_ms=random.randint(2000, 15000),
                avg_duration_ms=random.randint(1000, 5000),
                max_duration_ms=random.randint(3000, 10000),
                total_duration_ms=random.randint(10000, 50000),
                total_reads=random.randint(500000, 2000000),  # High I/O
                total_writes=random.randint(100000, 800000),  # High I/O
                username=random.choice(users),
                application_name=random.choice(applications),
                host_name=f'SRV-{random.randint(100, 999)}',
                first_execution=current_time - timedelta(hours=random.randint(1, 24)),
                last_execution=current_time - timedelta(minutes=random.randint(5, 120))
            )
            queries_created += 1
        
        # Create Frequent queries (high execution count)
        for i, query_text in enumerate(frequent_queries):
            query_hash = hashlib.md5(query_text.encode()).hexdigest()[:16]
            
            DatabaseQuery.objects.create(
                server=server,
                query_hash=query_hash,
                query_text=query_text,
                execution_count=random.randint(1000, 5000),  # High frequency
                total_cpu_ms=random.randint(5000, 25000),
                avg_duration_ms=random.randint(50, 500),
                max_duration_ms=random.randint(200, 1000),
                total_duration_ms=random.randint(50000, 250000),
                total_reads=random.randint(10000, 100000),
                total_writes=random.randint(0, 5000),
                username=random.choice(users),
                application_name=random.choice(applications),
                host_name=f'APP-{random.randint(100, 999)}',
                first_execution=current_time - timedelta(hours=random.randint(1, 24)),
                last_execution=current_time - timedelta(minutes=random.randint(1, 30))
            )
            queries_created += 1
        
        # Create Long-running queries (high duration)
        for i, query_text in enumerate(long_running_queries):
            query_hash = hashlib.md5(query_text.encode()).hexdigest()[:16]
            
            DatabaseQuery.objects.create(
                server=server,
                query_hash=query_hash,
                query_text=query_text,
                execution_count=random.randint(1, 10),
                total_cpu_ms=random.randint(10000, 50000),
                avg_duration_ms=random.randint(30000, 120000),  # Long duration
                max_duration_ms=random.randint(60000, 300000),  # Very long max
                total_duration_ms=random.randint(60000, 600000),
                total_reads=random.randint(100000, 500000),
                total_writes=random.randint(50000, 200000),
                username=random.choice(users),
                application_name=random.choice(applications),
                host_name=f'DBA-{random.randint(100, 999)}',
                first_execution=current_time - timedelta(hours=random.randint(1, 24)),
                last_execution=current_time - timedelta(minutes=random.randint(10, 300))
            )
            queries_created += 1
        
        return queries_created 