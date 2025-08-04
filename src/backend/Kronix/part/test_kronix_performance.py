"""Performance tests for Kronix LIMS customization with large datasets."""

import time
from django.test import TestCase, TransactionTestCase
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from django.test.utils import override_settings
from django.db import connection
from django.test import Client
from datetime import timedelta, datetime
from rest_framework.test import APIClient
from rest_framework import status

from part.models import Part, PartCategory
from stock.models import StockItem, StockLocation, StockTransaction
from notifications.models import NotificationAlert
from notifications.tasks import check_low_stock_alerts, check_old_stock_alerts


class DashboardPerformanceTest(TransactionTestCase):
    """Test dashboard performance with large datasets."""

    def setUp(self):
        """Set up large dataset for performance testing."""
        self.client = APIClient()

        self.user = User.objects.create_user(
            username="perftest_user", email="perf@test.com", password="test123"
        )

        # Create categories
        self.categories = []
        for i in range(10):
            category = PartCategory.objects.create(
                name=f"Category {i+1}", description=f"Test category {i+1}"
            )
            self.categories.append(category)

        # Create locations
        self.locations = []
        for i in range(5):
            location = StockLocation.objects.create(
                name=f"Location {i+1}", description=f"Test location {i+1}"
            )
            self.locations.append(location)

    def create_large_dataset(self, part_count=1000, transactions_per_part=10):
        """Create a large dataset for performance testing."""
        print(
            f"Creating {part_count} parts with {transactions_per_part} transactions each..."
        )

        start_time = time.time()

        # Create parts in batches for better performance
        batch_size = 100
        parts = []

        for batch_start in range(0, part_count, batch_size):
            batch_parts = []
            batch_end = min(batch_start + batch_size, part_count)

            for i in range(batch_start, batch_end):
                part = Part(
                    name=f"Performance Test Part {i+1}",
                    description=f"Part {i+1} for performance testing",
                    category=self.categories[i % len(self.categories)],
                    datasheet_link=f"https://example.com/part{i+1}.pdf",
                    critical_low_threshold=50 + (i % 100),  # Vary thresholds
                )
                batch_parts.append(part)

            # Bulk create parts
            Part.objects.bulk_create(batch_parts)
            parts.extend(batch_parts)

        # Refresh parts to get IDs
        parts = list(Part.objects.filter(name__startswith="Performance Test Part"))

        # Create stock items in batches
        stock_items = []
        for i, part in enumerate(parts):
            stock_item = StockItem(
                part=part,
                quantity=100 + (i % 200),  # Vary quantities
                location=self.locations[i % len(self.locations)],
            )
            stock_items.append(stock_item)

        StockItem.objects.bulk_create(stock_items)
        stock_items = list(StockItem.objects.filter(part__in=parts))

        # Create transactions in batches
        transactions = []
        base_date = timezone.now() - timedelta(days=365)

        for stock_item in stock_items:
            for j in range(transactions_per_part):
                transaction_date = base_date + timedelta(
                    days=j * (365 // transactions_per_part)
                )

                transaction = StockTransaction(
                    part=stock_item.part,
                    user=self.user if j % 2 == 0 else None,
                    movement_type="Inward" if j % 2 == 0 else "Outward",
                    quantity_changed=10 + (j % 20),
                    transaction_date=transaction_date,
                    reason_project=f"Performance Test Project {j+1}",
                    notes=f"Performance test transaction {j+1}",
                )
                transactions.append(transaction)

        # Bulk create transactions in smaller batches to avoid memory issues
        transaction_batch_size = 1000
        for i in range(0, len(transactions), transaction_batch_size):
            batch = transactions[i : i + transaction_batch_size]
            StockTransaction.objects.bulk_create(batch)

        creation_time = time.time() - start_time
        print(f"Dataset creation completed in {creation_time:.2f} seconds")

        return parts, stock_items

    def test_dashboard_api_performance_large_dataset(self):
        """Test dashboard API performance with large dataset."""
        # Create large dataset
        parts, stock_items = self.create_large_dataset(
            part_count=500, transactions_per_part=5
        )

        self.client.force_authenticate(user=self.user)

        # Test dashboard metrics API performance
        url = reverse("api-dashboard-metrics")

        # Warm up query cache
        self.client.get(url)

        # Measure performance
        start_time = time.time()
        response = self.client.get(url)
        end_time = time.time()

        query_time = end_time - start_time

        # API should respond within 2 seconds even with large dataset
        self.assertLess(
            query_time, 2.0, f"Dashboard API took {query_time:.2f}s, should be < 2.0s"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Verify response contains expected data
        self.assertIn("summary_stats", response.data)
        self.assertIn("monthly_inward", response.data)
        self.assertIn("monthly_outward", response.data)
        self.assertIn("low_stock_items", response.data)

        # Check database query count
        with self.assertNumQueries(lessThan=20):  # Should use efficient queries
            self.client.get(url)

    def test_notification_generation_performance(self):
        """Test notification generation performance with large dataset."""
        # Create dataset with many low stock items
        parts, stock_items = self.create_large_dataset(
            part_count=200, transactions_per_part=2
        )

        # Set many parts to low stock condition
        low_stock_count = 0
        for i, stock_item in enumerate(stock_items[:100]):  # First 100 items
            if i % 2 == 0:  # Every other item
                stock_item.quantity = 10  # Below most thresholds
                stock_item.save()
                low_stock_count += 1

        # Measure low stock alert generation performance
        start_time = time.time()
        result = check_low_stock_alerts()
        end_time = time.time()

        generation_time = end_time - start_time

        # Should complete within 5 seconds
        self.assertLess(
            generation_time,
            5.0,
            f"Low stock check took {generation_time:.2f}s, should be < 5.0s",
        )

        # Verify correct number of alerts were created
        self.assertGreater(result["alerts_created"], 0)
        self.assertLessEqual(result["alerts_created"], low_stock_count)

    def test_old_stock_alert_performance(self):
        """Test old stock alert generation performance."""
        # Create dataset with old stock items
        parts, stock_items = self.create_large_dataset(
            part_count=150, transactions_per_part=1
        )

        # Set many parts to old stock condition
        old_date = timezone.now() - timedelta(days=120)
        old_stock_count = 0

        for i, part in enumerate(parts[:75]):  # First 75 parts
            if i % 3 == 0:  # Every third part
                part.last_outward_date = old_date
                part.save()
                old_stock_count += 1

        # Measure old stock alert generation performance
        start_time = time.time()
        result = check_old_stock_alerts()
        end_time = time.time()

        generation_time = end_time - start_time

        # Should complete within 3 seconds
        self.assertLess(
            generation_time,
            3.0,
            f"Old stock check took {generation_time:.2f}s, should be < 3.0s",
        )

        # Verify alerts were created
        self.assertGreater(result["alerts_created"], 0)

    def test_transaction_logging_performance(self):
        """Test transaction logging performance with high volume."""
        # Create smaller dataset for transaction testing
        parts, stock_items = self.create_large_dataset(
            part_count=50, transactions_per_part=1
        )

        # Test bulk transaction creation performance
        stock_item = stock_items[0]
        transaction_count = 100

        start_time = time.time()

        for i in range(transaction_count):
            # Alternate between add and take stock
            if i % 2 == 0:
                stock_item.add_stock(
                    quantity=5,
                    user=self.user,
                    notes=f"Bulk test {i}",
                    reason_project=f"Bulk Project {i}",
                )
            else:
                stock_item.take_stock(
                    quantity=3,
                    user=self.user,
                    notes=f"Bulk test {i}",
                    reason_project=f"Bulk Project {i}",
                )

        end_time = time.time()
        transaction_time = end_time - start_time

        # Should average less than 50ms per transaction
        avg_time_per_transaction = transaction_time / transaction_count
        self.assertLess(
            avg_time_per_transaction,
            0.05,
            f"Average transaction time {avg_time_per_transaction:.3f}s, should be < 0.05s",
        )

        # Verify all transactions were logged
        logged_transactions = StockTransaction.objects.filter(
            part=stock_item.part, reason_project__startswith="Bulk Project"
        ).count()
        self.assertEqual(logged_transactions, transaction_count)

    def test_database_query_optimization(self):
        """Test that database queries are optimized for large datasets."""
        # Create moderate dataset
        parts, stock_items = self.create_large_dataset(
            part_count=100, transactions_per_part=5
        )

        self.client.force_authenticate(user=self.user)

        # Test dashboard metrics with query counting
        url = reverse("api-dashboard-metrics")

        with self.assertNumQueries(lessThan=15):  # Should use efficient joins
            response = self.client.get(url)
            self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Test notification list with query counting
        notifications_url = reverse("api-notification-list")

        # Create some notifications first
        for i in range(10):
            NotificationAlert.objects.create(
                part=parts[i],
                alert_type="low_stock",
                message=f"Test alert {i}",
                severity="high",
            )

        with self.assertNumQueries(
            lessThan=10
        ):  # Should use select_related/prefetch_related
            response = self.client.get(notifications_url)
            self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_memory_usage_large_dataset(self):
        """Test memory usage with large datasets."""
        import psutil
        import os

        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB

        # Create large dataset
        parts, stock_items = self.create_large_dataset(
            part_count=300, transactions_per_part=3
        )

        # Perform dashboard operations
        self.client.force_authenticate(user=self.user)
        url = reverse("api-dashboard-metrics")

        for _ in range(5):  # Multiple requests
            response = self.client.get(url)
            self.assertEqual(response.status_code, status.HTTP_200_OK)

        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory

        # Memory increase should be reasonable (less than 100MB for this test)
        self.assertLess(
            memory_increase,
            100,
            f"Memory increased by {memory_increase:.1f}MB, should be < 100MB",
        )

    def test_concurrent_dashboard_requests(self):
        """Test dashboard performance under concurrent load."""
        import threading
        import queue

        # Create dataset
        parts, stock_items = self.create_large_dataset(
            part_count=200, transactions_per_part=3
        )

        self.client.force_authenticate(user=self.user)
        url = reverse("api-dashboard-metrics")

        # Test concurrent requests
        num_threads = 5
        requests_per_thread = 3
        results = queue.Queue()

        def make_requests():
            thread_client = APIClient()
            thread_client.force_authenticate(user=self.user)

            thread_times = []
            for _ in range(requests_per_thread):
                start_time = time.time()
                response = thread_client.get(url)
                end_time = time.time()

                thread_times.append(
                    {"time": end_time - start_time, "status": response.status_code}
                )

            results.put(thread_times)

        # Start threads
        threads = []
        for _ in range(num_threads):
            thread = threading.Thread(target=make_requests)
            threads.append(thread)
            thread.start()

        # Wait for completion
        for thread in threads:
            thread.join()

        # Analyze results
        all_times = []
        all_statuses = []

        while not results.empty():
            thread_results = results.get()
            for result in thread_results:
                all_times.append(result["time"])
                all_statuses.append(result["status"])

        # All requests should succeed
        self.assertTrue(all(status == 200 for status in all_statuses))

        # Average response time should be reasonable under load
        avg_time = sum(all_times) / len(all_times)
        max_time = max(all_times)

        self.assertLess(
            avg_time, 3.0, f"Average response time {avg_time:.2f}s under load"
        )
        self.assertLess(max_time, 5.0, f"Max response time {max_time:.2f}s under load")

    def test_pagination_performance(self):
        """Test pagination performance with large datasets."""
        # Create large dataset
        parts, stock_items = self.create_large_dataset(
            part_count=500, transactions_per_part=2
        )

        self.client.force_authenticate(user=self.user)

        # Test parts list pagination
        parts_url = reverse("api-part-list")

        # Test first page
        start_time = time.time()
        response = self.client.get(parts_url, {"limit": 50, "offset": 0})
        first_page_time = time.time() - start_time

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertLess(first_page_time, 1.0, "First page should load quickly")

        # Test middle page
        start_time = time.time()
        response = self.client.get(parts_url, {"limit": 50, "offset": 250})
        middle_page_time = time.time() - start_time

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertLess(
            middle_page_time, 1.5, "Middle page should load reasonably fast"
        )

        # Test last page
        start_time = time.time()
        response = self.client.get(parts_url, {"limit": 50, "offset": 450})
        last_page_time = time.time() - start_time

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertLess(last_page_time, 1.5, "Last page should load reasonably fast")

    def test_search_performance(self):
        """Test search performance with large datasets."""
        # Create dataset with searchable content
        parts, stock_items = self.create_large_dataset(
            part_count=300, transactions_per_part=1
        )

        self.client.force_authenticate(user=self.user)
        parts_url = reverse("api-part-list")

        # Test search by name
        start_time = time.time()
        response = self.client.get(parts_url, {"search": "Performance Test Part 1"})
        search_time = time.time() - start_time

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertLess(
            search_time, 1.0, f"Search took {search_time:.2f}s, should be < 1.0s"
        )

        # Test wildcard search
        start_time = time.time()
        response = self.client.get(parts_url, {"search": "Performance"})
        wildcard_time = time.time() - start_time

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertLess(
            wildcard_time, 2.0, f"Wildcard search took {wildcard_time:.2f}s"
        )

    def test_cleanup_performance(self):
        """Test cleanup operations performance."""
        # Create dataset with old notifications
        parts, stock_items = self.create_large_dataset(
            part_count=100, transactions_per_part=1
        )

        # Create many old notifications
        old_date = timezone.now() - timedelta(days=40)
        notifications = []

        for i, part in enumerate(parts[:50]):
            notification = NotificationAlert(
                part=part,
                alert_type="low_stock",
                message=f"Old notification {i}",
                severity="medium",
                is_read=True,
                created_date=old_date,
            )
            notifications.append(notification)

        NotificationAlert.objects.bulk_create(notifications)

        # Update created_date for bulk created objects
        NotificationAlert.objects.filter(message__startswith="Old notification").update(
            created_date=old_date
        )

        # Test cleanup performance
        start_time = time.time()
        deleted_count = NotificationAlert.cleanup_old_alerts(30)
        cleanup_time = time.time() - start_time

        self.assertLess(cleanup_time, 2.0, f"Cleanup took {cleanup_time:.2f}s")
        self.assertEqual(deleted_count, 50)


class IndexOptimizationTest(TestCase):
    """Test database index optimization for custom fields."""

    def test_database_indexes_exist(self):
        """Test that proper database indexes exist for performance."""
        from django.db import connection

        # Get database introspection
        introspection = connection.introspection

        # Check Part model indexes
        part_indexes = introspection.get_indexes(connection.cursor(), "part_part")

        # Should have indexes on custom fields
        index_columns = []
        for index_info in part_indexes.values():
            index_columns.extend(index_info["columns"])

        # Critical fields should be indexed
        critical_fields = ["critical_low_threshold", "last_outward_date"]
        for field in critical_fields:
            self.assertIn(field, index_columns, f"Index missing for {field} field")

        # Check StockTransaction model indexes
        transaction_indexes = introspection.get_indexes(
            connection.cursor(), "stock_stocktransaction"
        )

        transaction_index_columns = []
        for index_info in transaction_indexes.values():
            transaction_index_columns.extend(index_info["columns"])

        # Transaction fields should be indexed
        transaction_fields = ["part_id", "transaction_date", "movement_type"]
        for field in transaction_fields:
            self.assertIn(
                field, transaction_index_columns, f"Index missing for {field} field"
            )

    def test_query_plan_optimization(self):
        """Test that database queries use optimal execution plans."""
        from django.db import connection

        # Create test data
        category = PartCategory.objects.create(
            name="Index Test Category", description="Category for index testing"
        )

        # Create parts with various thresholds
        parts = []
        for i in range(100):
            part = Part.objects.create(
                name=f"Index Test Part {i}",
                description=f"Part {i} for index testing",
                category=category,
                datasheet_link=f"https://example.com/part{i}.pdf",
                critical_low_threshold=50 + i,
            )
            parts.append(part)

        # Test low stock query uses index
        with connection.cursor() as cursor:
            # This query should use the critical_low_threshold index
            cursor.execute(
                """
                EXPLAIN QUERY PLAN 
                SELECT * FROM part_part 
                WHERE critical_low_threshold > 75
            """
            )

            plan = cursor.fetchall()
            plan_text = " ".join([str(row) for row in plan])

            # Should use index scan, not table scan
            self.assertNotIn("SCAN TABLE", plan_text.upper())

    def test_composite_index_usage(self):
        """Test that composite indexes are used effectively."""
        # Create test data with stock items
        category = PartCategory.objects.create(
            name="Composite Index Test",
            description="Category for composite index testing",
        )

        location = StockLocation.objects.create(
            name="Index Test Location", description="Location for index testing"
        )

        user = User.objects.create_user(
            username="index_test_user", email="index@test.com", password="test123"
        )

        # Create parts and transactions
        for i in range(50):
            part = Part.objects.create(
                name=f"Composite Test Part {i}",
                description=f"Part {i} for composite index testing",
                category=category,
                datasheet_link=f"https://example.com/composite{i}.pdf",
                critical_low_threshold=25,
            )

            stock_item = StockItem.objects.create(
                part=part, quantity=100, location=location
            )

            # Create transactions
            for j in range(5):
                StockTransaction.objects.create(
                    part=part,
                    user=user,
                    movement_type="Inward" if j % 2 == 0 else "Outward",
                    quantity_changed=10,
                    reason_project=f"Index Test {j}",
                )

        # Test complex query performance
        start_time = time.time()

        # Query that should benefit from composite indexes
        transactions = StockTransaction.objects.filter(
            part__critical_low_threshold__lt=50,
            movement_type="Outward",
            transaction_date__gte=timezone.now() - timedelta(days=30),
        ).select_related("part", "user")[:20]

        # Force evaluation
        list(transactions)

        query_time = time.time() - start_time

        # Should be fast with proper indexes
        self.assertLess(
            query_time, 0.1, f"Complex query took {query_time:.3f}s, should be < 0.1s"
        )
