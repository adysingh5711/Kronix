"""Performance validation tests for Kronix LIMS optimizations."""

import time
from django.test import TestCase, TransactionTestCase
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from django.test.utils import override_settings
from django.db import connection
from django.core.cache import cache
from datetime import timedelta
from rest_framework.test import APIClient
from rest_framework import status

from part.models import Part, PartCategory
from stock.models import StockItem, StockLocation, StockTransaction
from notifications.models import NotificationAlert
from notifications.cache_manager import DashboardCacheManager, QueryResultCache
from notifications.performance_monitor import QueryPerformanceMonitor


class PerformanceOptimizationValidationTest(TransactionTestCase):
    """Test that performance optimizations work as expected."""

    def setUp(self):
        """Set up test data for performance validation."""
        self.client = APIClient()

        self.user = User.objects.create_user(
            username="perf_user", email="perf@test.com", password="test123"
        )

        # Create test data structure
        self.category = PartCategory.objects.create(
            name="Performance Test Category",
            description="Category for performance testing",
        )

        self.location = StockLocation.objects.create(
            name="Performance Test Location",
            description="Location for performance testing",
        )

    def create_performance_dataset(self, part_count=200, transactions_per_part=5):
        """Create a dataset for performance testing."""
        print(
            f"Creating performance dataset: {part_count} parts, {transactions_per_part} transactions each"
        )

        # Create parts in batches
        parts = []
        for i in range(part_count):
            part = Part.objects.create(
                name=f"Perf Part {i+1}",
                description=f"Performance test part {i+1}",
                category=self.category,
                datasheet_link=f"https://example.com/perf_part_{i+1}.pdf",
                critical_low_threshold=50 + (i % 50),
            )
            parts.append(part)

        # Create stock items
        stock_items = []
        for i, part in enumerate(parts):
            stock_item = StockItem.objects.create(
                part=part, quantity=100 + (i % 100), location=self.location
            )
            stock_items.append(stock_item)

        # Create transactions
        for i, part in enumerate(parts):
            for j in range(transactions_per_part):
                StockTransaction.objects.create(
                    part=part,
                    user=self.user,
                    movement_type="Inward" if j % 2 == 0 else "Outward",
                    quantity_changed=10 + (j % 10),
                    reason_project=f"Perf Project {j+1}",
                    notes=f"Performance test transaction {j+1}",
                )

        return parts, stock_items

    def test_database_indexes_improve_performance(self):
        """Test that database indexes improve query performance."""
        # Create dataset
        parts, stock_items = self.create_performance_dataset(100, 3)

        # Test low stock query performance
        start_time = time.time()

        # This query should use the low_stock_idx index
        low_stock_parts = Part.objects.filter(
            active=True,
            critical_low_threshold__gt=0,
            total_stock__lt=F("critical_low_threshold"),
        ).count()

        low_stock_time = time.time() - start_time

        # Should be fast with proper indexes
        self.assertLess(
            low_stock_time,
            0.1,
            f"Low stock query took {low_stock_time:.3f}s, should be < 0.1s",
        )

        # Test old stock query performance
        start_time = time.time()

        three_months_ago = timezone.now() - timedelta(days=90)
        old_stock_parts = Part.objects.filter(
            active=True, total_stock__gt=0, last_outward_date__lt=three_months_ago
        ).count()

        old_stock_time = time.time() - start_time

        # Should be fast with proper indexes
        self.assertLess(
            old_stock_time,
            0.1,
            f"Old stock query took {old_stock_time:.3f}s, should be < 0.1s",
        )

    def test_optimized_dashboard_api_performance(self):
        """Test that optimized dashboard API performs better."""
        # Create dataset
        parts, stock_items = self.create_performance_dataset(150, 4)

        self.client.force_authenticate(user=self.user)

        # Clear cache to ensure we're testing actual query performance
        cache.clear()

        # Test optimized dashboard API
        url = reverse("api-dashboard-metrics")

        with QueryPerformanceMonitor() as monitor:
            response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        stats = monitor.get_stats()

        # Verify performance improvements
        self.assertLess(
            stats["total_time"],
            2.0,
            f"Dashboard API took {stats['total_time']:.3f}s, should be < 2.0s",
        )

        self.assertLess(
            stats["total_queries"],
            15,
            f"Dashboard API used {stats['total_queries']} queries, should be < 15",
        )

        self.assertLess(
            stats["max_query_time"],
            0.5,
            f"Slowest query took {stats['max_query_time']:.3f}s, should be < 0.5s",
        )

    def test_cache_effectiveness(self):
        """Test that caching improves performance."""
        # Create dataset
        parts, stock_items = self.create_performance_dataset(100, 3)

        self.client.force_authenticate(user=self.user)
        url = reverse("api-dashboard-metrics")

        # Clear cache
        cache.clear()

        # First request (no cache)
        start_time = time.time()
        response1 = self.client.get(url)
        first_request_time = time.time() - start_time

        self.assertEqual(response1.status_code, status.HTTP_200_OK)

        # Second request (should use cache)
        start_time = time.time()
        response2 = self.client.get(url)
        second_request_time = time.time() - start_time

        self.assertEqual(response2.status_code, status.HTTP_200_OK)

        # Cached request should be significantly faster
        self.assertLess(
            second_request_time,
            first_request_time * 0.5,
            f"Cached request ({second_request_time:.3f}s) should be much faster than "
            f"uncached request ({first_request_time:.3f}s)",
        )

        # Verify data is the same
        self.assertEqual(
            response1.data["summary_stats"]["total_active_parts"],
            response2.data["summary_stats"]["total_active_parts"],
        )

    def test_query_result_cache_performance(self):
        """Test that query result caching improves performance."""
        # Create dataset
        parts, stock_items = self.create_performance_dataset(80, 3)

        # Clear cache
        cache.clear()

        # Test monthly transactions cache
        start_time = time.time()
        result1 = QueryResultCache.get_monthly_transactions(12)
        first_query_time = time.time() - start_time

        start_time = time.time()
        result2 = QueryResultCache.get_monthly_transactions(12)
        second_query_time = time.time() - start_time

        # Second query should be much faster (cached)
        self.assertLess(
            second_query_time,
            first_query_time * 0.1,
            f"Cached query ({second_query_time:.3f}s) should be much faster than "
            f"uncached query ({first_query_time:.3f}s)",
        )

        # Results should be identical
        self.assertEqual(result1, result2)

    def test_optimized_notification_queries(self):
        """Test that notification queries are optimized."""
        # Create dataset with notifications
        parts, stock_items = self.create_performance_dataset(50, 2)

        # Create notifications
        for i, part in enumerate(parts[:20]):
            NotificationAlert.objects.create(
                part=part,
                alert_type="low_stock",
                message=f"Low stock alert for {part.name}",
                severity="high",
            )

        self.client.force_authenticate(user=self.user)

        # Test notification list API
        notifications_url = reverse("api-notification-list")

        with QueryPerformanceMonitor() as monitor:
            response = self.client.get(notifications_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        stats = monitor.get_stats()

        # Should use efficient queries with select_related
        self.assertLess(
            stats["total_queries"],
            5,
            f"Notification list used {stats['total_queries']} queries, should be < 5",
        )

        self.assertLess(
            stats["total_time"],
            0.5,
            f"Notification list took {stats['total_time']:.3f}s, should be < 0.5s",
        )

    def test_bulk_operations_performance(self):
        """Test that bulk operations perform better than individual operations."""
        # Test bulk notification creation vs individual creation
        parts, stock_items = self.create_performance_dataset(50, 1)

        # Test individual creation
        start_time = time.time()
        for i, part in enumerate(parts[:10]):
            NotificationAlert.objects.create(
                part=part,
                alert_type="low_stock",
                message=f"Individual alert {i}",
                severity="medium",
            )
        individual_time = time.time() - start_time

        # Test bulk creation
        bulk_alerts = []
        for i, part in enumerate(parts[10:20]):
            bulk_alerts.append(
                NotificationAlert(
                    part=part,
                    alert_type="low_stock",
                    message=f"Bulk alert {i}",
                    severity="medium",
                )
            )

        start_time = time.time()
        NotificationAlert.objects.bulk_create(bulk_alerts)
        bulk_time = time.time() - start_time

        # Bulk operations should be faster
        self.assertLess(
            bulk_time,
            individual_time,
            f"Bulk creation ({bulk_time:.3f}s) should be faster than "
            f"individual creation ({individual_time:.3f}s)",
        )

    def test_pagination_performance(self):
        """Test that pagination doesn't degrade performance significantly."""
        # Create large dataset
        parts, stock_items = self.create_performance_dataset(200, 2)

        self.client.force_authenticate(user=self.user)
        parts_url = reverse("api-part-list")

        # Test different page sizes
        page_sizes = [10, 50, 100]
        times = []

        for page_size in page_sizes:
            start_time = time.time()
            response = self.client.get(parts_url, {"limit": page_size, "offset": 0})
            request_time = time.time() - start_time

            self.assertEqual(response.status_code, status.HTTP_200_OK)
            times.append(request_time)

        # Larger page sizes shouldn't be dramatically slower
        # (within reason - 100 items shouldn't take 10x longer than 10 items)
        self.assertLess(
            times[2],
            times[0] * 5,
            f"Large page size ({times[2]:.3f}s) shouldn't be much slower than "
            f"small page size ({times[0]:.3f}s)",
        )

    def test_concurrent_request_performance(self):
        """Test performance under concurrent load."""
        import threading
        import queue

        # Create dataset
        parts, stock_items = self.create_performance_dataset(100, 3)

        self.client.force_authenticate(user=self.user)
        url = reverse("api-dashboard-metrics")

        # Test concurrent requests
        num_threads = 3
        requests_per_thread = 2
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

        # Performance shouldn't degrade too much under concurrent load
        avg_time = sum(all_times) / len(all_times)
        max_time = max(all_times)

        self.assertLess(
            avg_time,
            3.0,
            f"Average response time {avg_time:.2f}s under concurrent load",
        )
        self.assertLess(
            max_time, 5.0, f"Max response time {max_time:.2f}s under concurrent load"
        )

    def test_memory_usage_optimization(self):
        """Test that memory usage is optimized."""
        import psutil
        import os

        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB

        # Create and process large dataset
        parts, stock_items = self.create_performance_dataset(150, 4)

        self.client.force_authenticate(user=self.user)
        url = reverse("api-dashboard-metrics")

        # Make multiple requests
        for _ in range(10):
            response = self.client.get(url)
            self.assertEqual(response.status_code, status.HTTP_200_OK)

        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory

        # Memory increase should be reasonable
        self.assertLess(
            memory_increase,
            50,
            f"Memory increased by {memory_increase:.1f}MB, should be < 50MB",
        )

    def test_cache_invalidation_performance(self):
        """Test that cache invalidation doesn't significantly impact performance."""
        # Create dataset
        parts, stock_items = self.create_performance_dataset(80, 3)

        self.client.force_authenticate(user=self.user)
        url = reverse("api-dashboard-metrics")

        # Warm up cache
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Test cache invalidation performance
        start_time = time.time()
        DashboardCacheManager.invalidate_all_cache()
        invalidation_time = time.time() - start_time

        # Cache invalidation should be fast
        self.assertLess(
            invalidation_time,
            0.1,
            f"Cache invalidation took {invalidation_time:.3f}s, should be < 0.1s",
        )

        # Verify cache was actually invalidated
        cached_data = DashboardCacheManager.get_cached_metrics(self.user.id)
        self.assertIsNone(cached_data)

    def test_database_connection_efficiency(self):
        """Test that database connections are used efficiently."""
        # Create dataset
        parts, stock_items = self.create_performance_dataset(60, 2)

        self.client.force_authenticate(user=self.user)

        # Test multiple API endpoints
        endpoints = [
            reverse("api-dashboard-metrics"),
            reverse("api-notification-list"),
            reverse("api-notification-statistics"),
        ]

        initial_query_count = len(connection.queries)

        for endpoint in endpoints:
            response = self.client.get(endpoint)
            self.assertEqual(response.status_code, status.HTTP_200_OK)

        final_query_count = len(connection.queries)
        total_queries = final_query_count - initial_query_count

        # Should use reasonable number of queries across all endpoints
        self.assertLess(
            total_queries,
            30,
            f"Total queries across all endpoints: {total_queries}, should be < 30",
        )

    def test_query_optimization_effectiveness(self):
        """Test that query optimizations are effective."""
        # Create dataset with specific conditions for optimization testing
        parts, stock_items = self.create_performance_dataset(100, 3)

        # Set up low stock conditions
        for i, stock_item in enumerate(stock_items[:20]):
            stock_item.quantity = 10  # Below most thresholds
            stock_item.save()

        # Set up old stock conditions
        old_date = timezone.now() - timedelta(days=120)
        for part in parts[20:40]:
            part.last_outward_date = old_date
            part.save()

        self.client.force_authenticate(user=self.user)
        url = reverse("api-dashboard-metrics")

        # Test with query monitoring
        with QueryPerformanceMonitor() as monitor:
            response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        stats = monitor.get_stats()

        # Verify optimizations are working
        self.assertLess(
            stats["total_time"],
            1.5,
            f"Optimized dashboard took {stats['total_time']:.3f}s, should be < 1.5s",
        )

        self.assertLess(
            stats["avg_query_time"],
            0.1,
            f"Average query time {stats['avg_query_time']:.3f}s, should be < 0.1s",
        )

        # Verify response contains expected data
        self.assertIn("low_stock_items", response.data)
        self.assertIn("old_stock_items", response.data)
        self.assertGreater(len(response.data["low_stock_items"]), 0)
        self.assertGreater(len(response.data["old_stock_items"]), 0)

    def test_index_usage_verification(self):
        """Verify that database indexes are being used."""
        # Create dataset
        parts, stock_items = self.create_performance_dataset(50, 2)

        # Test that indexes are used for common queries
        with connection.cursor() as cursor:
            # Test low stock query uses index
            cursor.execute(
                "EXPLAIN ANALYZE SELECT * FROM part_part WHERE active = true AND critical_low_threshold > 0 AND total_stock < critical_low_threshold"
            )
            explain_result = cursor.fetchall()

            # Convert result to string for analysis
            explain_text = " ".join([str(row) for row in explain_result])

            # Should use index scan, not sequential scan
            self.assertNotIn(
                "Seq Scan",
                explain_text,
                "Low stock query should use index, not sequential scan",
            )

        print("Index usage verification completed successfully")
