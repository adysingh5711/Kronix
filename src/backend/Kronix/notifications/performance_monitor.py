"""Performance monitoring and query logging for Kronix LIMS dashboard."""

import time
import logging
from functools import wraps
from django.db import connection
from django.utils import timezone
from django.core.cache import cache
from django.conf import settings
import json

logger = logging.getLogger(__name__)


class QueryPerformanceMonitor:
    """Monitor and log database query performance."""

    def __init__(self):
        self.query_log = []
        self.start_time = None
        self.end_time = None

    def __enter__(self):
        """Start monitoring queries."""
        self.start_time = time.time()
        self.initial_query_count = len(connection.queries)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Stop monitoring and log results."""
        self.end_time = time.time()
        self.query_log = connection.queries[self.initial_query_count :]

        total_time = self.end_time - self.start_time
        query_count = len(self.query_log)

        if settings.DEBUG or getattr(settings, "LOG_QUERY_PERFORMANCE", False):
            logger.info(
                f"Query Performance: {query_count} queries in {total_time:.3f}s"
            )

            # Log slow queries
            for query in self.query_log:
                query_time = float(query["time"])
                if query_time > 0.1:  # Log queries taking more than 100ms
                    logger.warning(
                        f"Slow query ({query_time:.3f}s): {query['sql'][:200]}..."
                    )

    def get_stats(self):
        """Get performance statistics."""
        if not self.query_log:
            return {}

        query_times = [float(q["time"]) for q in self.query_log]
        total_time = self.end_time - self.start_time if self.end_time else 0

        return {
            "total_queries": len(self.query_log),
            "total_time": total_time,
            "db_time": sum(query_times),
            "avg_query_time": sum(query_times) / len(query_times),
            "max_query_time": max(query_times),
            "min_query_time": min(query_times),
            "slow_queries": len([t for t in query_times if t > 0.1]),
        }


def monitor_query_performance(func_name=None):
    """Decorator to monitor query performance of a function."""

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            monitor_name = func_name or f"{func.__module__}.{func.__name__}"

            with QueryPerformanceMonitor() as monitor:
                result = func(*args, **kwargs)

            stats = monitor.get_stats()
            if stats:
                # Log performance metrics
                logger.info(f"Performance [{monitor_name}]: {stats}")

                # Store metrics for analysis
                store_performance_metrics(monitor_name, stats)

            return result

        return wrapper

    return decorator


def store_performance_metrics(function_name, stats):
    """Store performance metrics for analysis."""
    cache_key = f"perf_metrics_{function_name}_{timezone.now().strftime('%Y%m%d_%H')}"

    # Get existing metrics for this hour
    existing_metrics = cache.get(cache_key, [])

    # Add new metrics
    metrics_entry = {
        "timestamp": timezone.now().isoformat(),
        "function": function_name,
        **stats,
    }
    existing_metrics.append(metrics_entry)

    # Keep only last 100 entries per hour
    if len(existing_metrics) > 100:
        existing_metrics = existing_metrics[-100:]

    # Cache for 2 hours
    cache.set(cache_key, existing_metrics, 7200)


class DashboardPerformanceAnalyzer:
    """Analyze dashboard performance patterns."""

    @staticmethod
    def get_performance_summary(hours_back=24):
        """Get performance summary for the last N hours."""
        summary = {
            "total_requests": 0,
            "avg_response_time": 0,
            "avg_db_time": 0,
            "avg_queries_per_request": 0,
            "slow_requests": 0,
            "functions": {},
        }

        current_time = timezone.now()

        for hour_offset in range(hours_back):
            hour_time = current_time - timezone.timedelta(hours=hour_offset)
            hour_key = hour_time.strftime("%Y%m%d_%H")

            # Get metrics for each monitored function
            for func_name in [
                "dashboard_metrics",
                "notification_statistics",
                "unread_count",
            ]:
                cache_key = f"perf_metrics_{func_name}_{hour_key}"
                metrics = cache.get(cache_key, [])

                if metrics:
                    func_stats = {
                        "requests": len(metrics),
                        "avg_total_time": sum(m["total_time"] for m in metrics)
                        / len(metrics),
                        "avg_db_time": sum(m["db_time"] for m in metrics)
                        / len(metrics),
                        "avg_queries": sum(m["total_queries"] for m in metrics)
                        / len(metrics),
                        "slow_requests": len(
                            [m for m in metrics if m["total_time"] > 1.0]
                        ),
                    }

                    if func_name not in summary["functions"]:
                        summary["functions"][func_name] = func_stats
                    else:
                        # Aggregate stats
                        existing = summary["functions"][func_name]
                        total_requests = existing["requests"] + func_stats["requests"]

                        if total_requests > 0:
                            summary["functions"][func_name] = {
                                "requests": total_requests,
                                "avg_total_time": (
                                    existing["avg_total_time"] * existing["requests"]
                                    + func_stats["avg_total_time"]
                                    * func_stats["requests"]
                                )
                                / total_requests,
                                "avg_db_time": (
                                    existing["avg_db_time"] * existing["requests"]
                                    + func_stats["avg_db_time"] * func_stats["requests"]
                                )
                                / total_requests,
                                "avg_queries": (
                                    existing["avg_queries"] * existing["requests"]
                                    + func_stats["avg_queries"] * func_stats["requests"]
                                )
                                / total_requests,
                                "slow_requests": existing["slow_requests"]
                                + func_stats["slow_requests"],
                            }

                    # Update overall summary
                    summary["total_requests"] += func_stats["requests"]
                    summary["slow_requests"] += func_stats["slow_requests"]

        # Calculate overall averages
        if summary["total_requests"] > 0:
            total_time = sum(
                stats["avg_total_time"] * stats["requests"]
                for stats in summary["functions"].values()
            )
            total_db_time = sum(
                stats["avg_db_time"] * stats["requests"]
                for stats in summary["functions"].values()
            )
            total_queries = sum(
                stats["avg_queries"] * stats["requests"]
                for stats in summary["functions"].values()
            )

            summary["avg_response_time"] = total_time / summary["total_requests"]
            summary["avg_db_time"] = total_db_time / summary["total_requests"]
            summary["avg_queries_per_request"] = (
                total_queries / summary["total_requests"]
            )

        return summary

    @staticmethod
    def identify_performance_issues():
        """Identify potential performance issues."""
        summary = DashboardPerformanceAnalyzer.get_performance_summary()
        issues = []

        # Check overall performance
        if summary["avg_response_time"] > 2.0:
            issues.append(
                {
                    "type": "slow_response",
                    "severity": "high",
                    "message": f"Average response time is {summary['avg_response_time']:.2f}s (target: <2.0s)",
                    "recommendation": "Consider optimizing database queries or adding more caching",
                }
            )

        if summary["avg_queries_per_request"] > 20:
            issues.append(
                {
                    "type": "too_many_queries",
                    "severity": "medium",
                    "message": f"Average queries per request: {summary['avg_queries_per_request']:.1f} (target: <20)",
                    "recommendation": "Review queries for N+1 problems and add select_related/prefetch_related",
                }
            )

        if (
            summary["total_requests"] > 0
            and (summary["slow_requests"] / summary["total_requests"]) > 0.1
        ):
            issues.append(
                {
                    "type": "high_slow_request_rate",
                    "severity": "high",
                    "message": f"Slow request rate: {(summary['slow_requests'] / summary['total_requests']) * 100:.1f}%",
                    "recommendation": "Investigate slow queries and consider adding database indexes",
                }
            )

        # Check function-specific issues
        for func_name, stats in summary["functions"].items():
            if stats["avg_total_time"] > 3.0:
                issues.append(
                    {
                        "type": "slow_function",
                        "severity": "high",
                        "function": func_name,
                        "message": f"{func_name} average time: {stats['avg_total_time']:.2f}s",
                        "recommendation": f"Optimize {func_name} implementation",
                    }
                )

            if stats["avg_queries"] > 30:
                issues.append(
                    {
                        "type": "function_too_many_queries",
                        "severity": "medium",
                        "function": func_name,
                        "message": f"{func_name} average queries: {stats['avg_queries']:.1f}",
                        "recommendation": f"Optimize database queries in {func_name}",
                    }
                )

        return issues

    @staticmethod
    def get_optimization_recommendations():
        """Get specific optimization recommendations."""
        issues = DashboardPerformanceAnalyzer.identify_performance_issues()
        recommendations = []

        # Group issues by type
        issue_types = {}
        for issue in issues:
            issue_type = issue["type"]
            if issue_type not in issue_types:
                issue_types[issue_type] = []
            issue_types[issue_type].append(issue)

        # Generate recommendations
        if "slow_response" in issue_types or "slow_function" in issue_types:
            recommendations.append(
                {
                    "priority": "high",
                    "category": "query_optimization",
                    "title": "Optimize Database Queries",
                    "actions": [
                        "Add database indexes for frequently queried fields",
                        "Use select_related() and prefetch_related() to reduce query count",
                        "Consider using raw SQL for complex aggregations",
                        "Implement query result caching for expensive operations",
                    ],
                }
            )

        if (
            "too_many_queries" in issue_types
            or "function_too_many_queries" in issue_types
        ):
            recommendations.append(
                {
                    "priority": "medium",
                    "category": "query_reduction",
                    "title": "Reduce Query Count",
                    "actions": [
                        "Review ORM usage for N+1 query problems",
                        "Combine multiple queries into single queries where possible",
                        "Use bulk operations for multiple record updates",
                        "Implement proper query optimization in serializers",
                    ],
                }
            )

        if "high_slow_request_rate" in issue_types:
            recommendations.append(
                {
                    "priority": "high",
                    "category": "infrastructure",
                    "title": "Infrastructure Optimization",
                    "actions": [
                        "Consider database connection pooling",
                        "Evaluate database server performance and resources",
                        "Implement application-level caching (Redis/Memcached)",
                        "Consider read replicas for read-heavy operations",
                    ],
                }
            )

        return recommendations


class QueryOptimizationSuggester:
    """Suggest query optimizations based on analysis."""

    @staticmethod
    def analyze_query_patterns():
        """Analyze query patterns and suggest optimizations."""
        suggestions = []

        # Analyze recent queries from connection
        if hasattr(connection, "queries") and connection.queries:
            recent_queries = connection.queries[-100:]  # Last 100 queries

            # Look for common patterns
            table_access_count = {}
            slow_queries = []

            for query in recent_queries:
                sql = query["sql"].upper()
                query_time = float(query["time"])

                # Count table accesses
                for table in [
                    "PART_PART",
                    "STOCK_STOCKTRANSACTION",
                    "NOTIFICATIONS_NOTIFICATIONALERT",
                ]:
                    if table in sql:
                        table_access_count[table] = table_access_count.get(table, 0) + 1

                # Identify slow queries
                if query_time > 0.1:
                    slow_queries.append(
                        {
                            "sql": (
                                query["sql"][:200] + "..."
                                if len(query["sql"]) > 200
                                else query["sql"]
                            ),
                            "time": query_time,
                        }
                    )

            # Generate suggestions based on analysis
            if table_access_count.get("PART_PART", 0) > 10:
                suggestions.append(
                    {
                        "type": "index_suggestion",
                        "table": "part_part",
                        "message": "High access to part_part table detected",
                        "suggestion": "Ensure indexes exist on critical_low_threshold, last_outward_date, and active fields",
                    }
                )

            if table_access_count.get("STOCK_STOCKTRANSACTION", 0) > 10:
                suggestions.append(
                    {
                        "type": "index_suggestion",
                        "table": "stock_stocktransaction",
                        "message": "High access to stock_stocktransaction table detected",
                        "suggestion": "Ensure indexes exist on transaction_date, movement_type, and part_id fields",
                    }
                )

            if slow_queries:
                suggestions.append(
                    {
                        "type": "slow_query_alert",
                        "count": len(slow_queries),
                        "message": f"Found {len(slow_queries)} slow queries",
                        "suggestion": "Review and optimize slow queries, consider adding appropriate indexes",
                        "examples": slow_queries[:3],  # Show first 3 examples
                    }
                )

        return suggestions


# Utility functions for performance monitoring
def log_dashboard_access(user_id, endpoint, response_time, query_count):
    """Log dashboard access for analysis."""
    log_entry = {
        "timestamp": timezone.now().isoformat(),
        "user_id": user_id,
        "endpoint": endpoint,
        "response_time": response_time,
        "query_count": query_count,
    }

    # Store in cache for analysis
    cache_key = f"dashboard_access_{timezone.now().strftime('%Y%m%d')}"
    access_log = cache.get(cache_key, [])
    access_log.append(log_entry)

    # Keep only last 1000 entries per day
    if len(access_log) > 1000:
        access_log = access_log[-1000:]

    cache.set(cache_key, access_log, 86400)  # Cache for 24 hours


def get_performance_report():
    """Generate a comprehensive performance report."""
    analyzer = DashboardPerformanceAnalyzer()
    suggester = QueryOptimizationSuggester()

    report = {
        "generated_at": timezone.now().isoformat(),
        "summary": analyzer.get_performance_summary(),
        "issues": analyzer.identify_performance_issues(),
        "recommendations": analyzer.get_optimization_recommendations(),
        "query_suggestions": suggester.analyze_query_patterns(),
    }

    return report


# Management command helper
def run_performance_analysis():
    """Run performance analysis and log results."""
    report = get_performance_report()

    logger.info("=== Dashboard Performance Report ===")
    logger.info(f"Total requests (24h): {report['summary']['total_requests']}")
    logger.info(f"Average response time: {report['summary']['avg_response_time']:.3f}s")
    logger.info(f"Average DB time: {report['summary']['avg_db_time']:.3f}s")
    logger.info(
        f"Average queries per request: {report['summary']['avg_queries_per_request']:.1f}"
    )
    logger.info(f"Slow requests: {report['summary']['slow_requests']}")

    if report["issues"]:
        logger.warning(f"Found {len(report['issues'])} performance issues:")
        for issue in report["issues"]:
            logger.warning(f"  - {issue['message']}")

    if report["recommendations"]:
        logger.info(
            f"Generated {len(report['recommendations'])} optimization recommendations"
        )

    return report
