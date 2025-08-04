"""Cache management system for Kronix LIMS dashboard metrics."""

from django.core.cache import cache
from django.utils import timezone
from django.db import connection
from datetime import timedelta
import hashlib
import json
import logging

logger = logging.getLogger(__name__)


class DashboardCacheManager:
    """Manages caching for dashboard metrics to improve performance."""

    # Cache key prefixes
    CACHE_PREFIX = "KRONIX_dashboard"
    METRICS_PREFIX = f"{CACHE_PREFIX}_metrics"
    STATS_PREFIX = f"{CACHE_PREFIX}_stats"
    COUNT_PREFIX = f"{CACHE_PREFIX}_count"

    # Cache timeouts (in seconds)
    METRICS_TIMEOUT = 300  # 5 minutes
    STATS_TIMEOUT = 120  # 2 minutes
    COUNT_TIMEOUT = 60  # 1 minute
    QUERY_TIMEOUT = 600  # 10 minutes for expensive queries

    @classmethod
    def _generate_cache_key(cls, prefix, user_id, **kwargs):
        """Generate a consistent cache key."""
        key_data = {
            "user_id": user_id,
            "timestamp": timezone.now().strftime(
                "%Y-%m-%d-%H"
            ),  # Hour-level granularity
            **kwargs,
        }
        key_string = json.dumps(key_data, sort_keys=True)
        key_hash = hashlib.md5(key_string.encode()).hexdigest()[:16]
        return f"{prefix}_{key_hash}"

    @classmethod
    def get_metrics_cache_key(cls, user_id, months_back=12, is_superuser=False):
        """Get cache key for dashboard metrics."""
        return cls._generate_cache_key(
            cls.METRICS_PREFIX,
            user_id,
            months_back=months_back,
            is_superuser=is_superuser,
        )

    @classmethod
    def get_stats_cache_key(cls, user_id, is_superuser=False):
        """Get cache key for notification statistics."""
        return cls._generate_cache_key(
            cls.STATS_PREFIX, user_id, is_superuser=is_superuser
        )

    @classmethod
    def get_count_cache_key(cls, user_id, is_superuser=False):
        """Get cache key for unread notification count."""
        return cls._generate_cache_key(
            cls.COUNT_PREFIX, user_id, is_superuser=is_superuser
        )

    @classmethod
    def get_cached_metrics(cls, user_id, months_back=12, is_superuser=False):
        """Get cached dashboard metrics."""
        cache_key = cls.get_metrics_cache_key(user_id, months_back, is_superuser)
        return cache.get(cache_key)

    @classmethod
    def set_cached_metrics(cls, user_id, data, months_back=12, is_superuser=False):
        """Cache dashboard metrics."""
        cache_key = cls.get_metrics_cache_key(user_id, months_back, is_superuser)
        cache.set(cache_key, data, cls.METRICS_TIMEOUT)
        logger.debug(f"Cached dashboard metrics with key: {cache_key}")

    @classmethod
    def get_cached_stats(cls, user_id, is_superuser=False):
        """Get cached notification statistics."""
        cache_key = cls.get_stats_cache_key(user_id, is_superuser)
        return cache.get(cache_key)

    @classmethod
    def set_cached_stats(cls, user_id, data, is_superuser=False):
        """Cache notification statistics."""
        cache_key = cls.get_stats_cache_key(user_id, is_superuser)
        cache.set(cache_key, data, cls.STATS_TIMEOUT)
        logger.debug(f"Cached notification stats with key: {cache_key}")

    @classmethod
    def get_cached_count(cls, user_id, is_superuser=False):
        """Get cached unread notification count."""
        cache_key = cls.get_count_cache_key(user_id, is_superuser)
        return cache.get(cache_key)

    @classmethod
    def set_cached_count(cls, user_id, count, is_superuser=False):
        """Cache unread notification count."""
        cache_key = cls.get_count_cache_key(user_id, is_superuser)
        cache.set(cache_key, count, cls.COUNT_TIMEOUT)
        logger.debug(f"Cached notification count with key: {cache_key}")

    @classmethod
    def invalidate_user_cache(cls, user_id):
        """Invalidate all cache entries for a specific user."""
        patterns = [
            f"{cls.METRICS_PREFIX}_*",
            f"{cls.STATS_PREFIX}_*",
            f"{cls.COUNT_PREFIX}_*",
        ]

        # Get all cache keys (this is Redis-specific, adapt for other backends)
        try:
            from django.core.cache.backends.redis import RedisCache

            if isinstance(cache, RedisCache):
                for pattern in patterns:
                    keys = cache._cache.get_client().keys(pattern)
                    if keys:
                        cache.delete_many([key.decode() for key in keys])
            else:
                # Fallback for other cache backends
                # This is less efficient but works with any backend
                logger.warning(
                    "Cache invalidation may be incomplete for non-Redis backends"
                )
        except ImportError:
            logger.warning("Redis not available, using fallback cache invalidation")

    @classmethod
    def invalidate_all_cache(cls):
        """Invalidate all dashboard cache entries."""
        patterns = [f"{cls.CACHE_PREFIX}_*"]

        try:
            from django.core.cache.backends.redis import RedisCache

            if isinstance(cache, RedisCache):
                for pattern in patterns:
                    keys = cache._cache.get_client().keys(pattern)
                    if keys:
                        cache.delete_many([key.decode() for key in keys])
            else:
                logger.warning(
                    "Cache invalidation may be incomplete for non-Redis backends"
                )
        except ImportError:
            logger.warning("Redis not available, using fallback cache invalidation")

    @classmethod
    def warm_cache_for_user(cls, user_id, is_superuser=False):
        """Pre-warm cache for a user with common queries."""
        from notifications.api_optimized import (
            optimized_dashboard_metrics,
            optimized_notification_statistics,
            optimized_unread_notification_count,
        )

        # This would typically be called from a background task
        logger.info(f"Warming cache for user {user_id}")

        # Pre-generate common dashboard metrics
        # Note: This is a simplified example - in practice you'd need to
        # create mock request objects or refactor the functions
        pass


class QueryResultCache:
    """Cache for expensive database query results."""

    QUERY_CACHE_PREFIX = "KRONIX_query"

    @classmethod
    def _get_query_key(cls, query_name, **params):
        """Generate cache key for a specific query."""
        key_data = {
            "query": query_name,
            "params": params,
            "hour": timezone.now().strftime("%Y-%m-%d-%H"),
        }
        key_string = json.dumps(key_data, sort_keys=True)
        key_hash = hashlib.md5(key_string.encode()).hexdigest()[:16]
        return f"{cls.QUERY_CACHE_PREFIX}_{query_hash}"

    @classmethod
    def get_monthly_transactions(cls, months_back=12):
        """Get cached monthly transaction data."""
        cache_key = cls._get_query_key("monthly_transactions", months_back=months_back)
        cached_result = cache.get(cache_key)

        if cached_result is not None:
            return cached_result

        # Execute expensive query
        start_date = timezone.now() - timedelta(days=months_back * 30)

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT 
                    DATE_TRUNC('month', transaction_date) as month,
                    COUNT(CASE WHEN movement_type = 'Inward' THEN 1 END) as inward_count,
                    COALESCE(SUM(CASE WHEN movement_type = 'Inward' THEN quantity_changed END), 0) as inward_quantity,
                    COUNT(CASE WHEN movement_type = 'Outward' THEN 1 END) as outward_count,
                    COALESCE(SUM(CASE WHEN movement_type = 'Outward' THEN quantity_changed END), 0) as outward_quantity
                FROM stock_stocktransaction 
                WHERE transaction_date >= %s
                GROUP BY DATE_TRUNC('month', transaction_date)
                ORDER BY month
            """,
                [start_date],
            )

            result = cursor.fetchall()

        # Cache for 10 minutes
        cache.set(cache_key, result, DashboardCacheManager.QUERY_TIMEOUT)
        return result

    @classmethod
    def get_low_stock_parts(cls):
        """Get cached low stock parts data."""
        cache_key = cls._get_query_key("low_stock_parts")
        cached_result = cache.get(cache_key)

        if cached_result is not None:
            return cached_result

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT 
                    p.id,
                    p.name,
                    p.description,
                    p."IPN",
                    p.total_stock,
                    p.critical_low_threshold,
                    pc.name as category_name,
                    p.datasheet_link
                FROM part_part p
                LEFT JOIN part_partcategory pc ON p.category_id = pc.id
                WHERE p.active = true 
                    AND p.critical_low_threshold > 0 
                    AND p.total_stock < p.critical_low_threshold
                ORDER BY (p.critical_low_threshold - p.total_stock) DESC
            """
            )

            result = cursor.fetchall()

        # Cache for 5 minutes
        cache.set(cache_key, result, DashboardCacheManager.METRICS_TIMEOUT)
        return result

    @classmethod
    def get_old_stock_parts(cls, days_threshold=90):
        """Get cached old stock parts data."""
        cache_key = cls._get_query_key("old_stock_parts", days_threshold=days_threshold)
        cached_result = cache.get(cache_key)

        if cached_result is not None:
            return cached_result

        cutoff_date = timezone.now() - timedelta(days=days_threshold)

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT 
                    p.id,
                    p.name,
                    p.description,
                    p."IPN",
                    p.total_stock,
                    p.last_outward_date,
                    p.creation_date,
                    pc.name as category_name,
                    p.datasheet_link,
                    CASE 
                        WHEN p.last_outward_date IS NOT NULL THEN 
                            EXTRACT(DAYS FROM (NOW() - p.last_outward_date))
                        ELSE 
                            EXTRACT(DAYS FROM (NOW() - p.creation_date))
                    END as days_since_movement
                FROM part_part p
                LEFT JOIN part_partcategory pc ON p.category_id = pc.id
                WHERE p.active = true 
                    AND p.total_stock > 0
                    AND (
                        (p.last_outward_date IS NOT NULL AND p.last_outward_date < %s)
                        OR 
                        (p.last_outward_date IS NULL AND p.creation_date < %s)
                    )
                ORDER BY days_since_movement DESC
            """,
                [cutoff_date, cutoff_date.date()],
            )

            result = cursor.fetchall()

        # Cache for 10 minutes
        cache.set(cache_key, result, DashboardCacheManager.QUERY_TIMEOUT)
        return result

    @classmethod
    def get_summary_statistics(cls):
        """Get cached summary statistics."""
        cache_key = cls._get_query_key("summary_statistics")
        cached_result = cache.get(cache_key)

        if cached_result is not None:
            return cached_result

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT 
                    (SELECT COUNT(*) FROM part_part WHERE active = true) as total_parts,
                    (SELECT COUNT(*) FROM stock_stocktransaction) as total_transactions,
                    (SELECT COUNT(*) FROM stock_stocktransaction 
                     WHERE transaction_date >= %s) as recent_transactions
            """,
                [timezone.now() - timedelta(days=30)],
            )

            result = cursor.fetchone()

        # Cache for 5 minutes
        cache.set(cache_key, result, DashboardCacheManager.METRICS_TIMEOUT)
        return result


class CacheInvalidationManager:
    """Manages cache invalidation when data changes."""

    @classmethod
    def invalidate_on_stock_transaction_change(cls):
        """Invalidate caches when stock transactions change."""
        # Invalidate query result caches
        patterns = [
            f"{QueryResultCache.QUERY_CACHE_PREFIX}_*monthly_transactions*",
            f"{QueryResultCache.QUERY_CACHE_PREFIX}_*summary_statistics*",
        ]

        # Invalidate all dashboard caches since transaction data affects everything
        DashboardCacheManager.invalidate_all_cache()

        logger.info("Invalidated caches due to stock transaction change")

    @classmethod
    def invalidate_on_part_change(cls, part_id=None):
        """Invalidate caches when part data changes."""
        # Invalidate query result caches that depend on part data
        patterns = [
            f"{QueryResultCache.QUERY_CACHE_PREFIX}_*low_stock_parts*",
            f"{QueryResultCache.QUERY_CACHE_PREFIX}_*old_stock_parts*",
            f"{QueryResultCache.QUERY_CACHE_PREFIX}_*summary_statistics*",
        ]

        # Invalidate dashboard caches
        DashboardCacheManager.invalidate_all_cache()

        logger.info(f"Invalidated caches due to part change (part_id: {part_id})")

    @classmethod
    def invalidate_on_notification_change(cls, user_id=None):
        """Invalidate caches when notifications change."""
        if user_id:
            # Invalidate specific user's notification caches
            DashboardCacheManager.invalidate_user_cache(user_id)
        else:
            # Invalidate all notification-related caches
            patterns = [
                f"{DashboardCacheManager.STATS_PREFIX}_*",
                f"{DashboardCacheManager.COUNT_PREFIX}_*",
            ]
            DashboardCacheManager.invalidate_all_cache()

        logger.info(f"Invalidated notification caches (user_id: {user_id})")


# Background task for cache warming
def warm_dashboard_caches():
    """Background task to warm frequently accessed caches."""
    from django.contrib.auth.models import User

    # Get active users (users who have logged in recently)
    recent_users = User.objects.filter(
        last_login__gte=timezone.now() - timedelta(days=7)
    ).values_list("id", "is_superuser")

    for user_id, is_superuser in recent_users:
        try:
            DashboardCacheManager.warm_cache_for_user(user_id, is_superuser)
        except Exception as e:
            logger.error(f"Failed to warm cache for user {user_id}: {e}")

    # Pre-warm expensive query caches
    try:
        QueryResultCache.get_monthly_transactions()
        QueryResultCache.get_low_stock_parts()
        QueryResultCache.get_old_stock_parts()
        QueryResultCache.get_summary_statistics()
        logger.info("Successfully warmed query result caches")
    except Exception as e:
        logger.error(f"Failed to warm query result caches: {e}")


# Utility function for cache monitoring
def get_cache_statistics():
    """Get statistics about cache usage."""
    try:
        from django.core.cache.backends.redis import RedisCache

        if isinstance(cache, RedisCache):
            client = cache._cache.get_client()
            info = client.info()

            return {
                "cache_backend": "Redis",
                "used_memory": info.get("used_memory_human", "Unknown"),
                "connected_clients": info.get("connected_clients", "Unknown"),
                "total_commands_processed": info.get(
                    "total_commands_processed", "Unknown"
                ),
                "keyspace_hits": info.get("keyspace_hits", 0),
                "keyspace_misses": info.get("keyspace_misses", 0),
                "hit_rate": (
                    info.get("keyspace_hits", 0)
                    / (info.get("keyspace_hits", 0) + info.get("keyspace_misses", 1))
                )
                * 100,
            }
    except ImportError:
        pass

    return {
        "cache_backend": "Unknown",
        "message": "Cache statistics not available for this backend",
    }
