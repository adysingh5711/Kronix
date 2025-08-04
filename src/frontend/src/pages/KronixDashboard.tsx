import { t } from '@lingui/core/macro';
import { Stack, Grid, Card, Text, Group, Badge, ActionIcon, Tooltip } from '@mantine/core';
import {
    IconDashboard,
    IconRefresh,
    IconTrendingUp,
    IconTrendingDown,
    IconAlertTriangle,
    IconClock,
    IconPackage,
    IconChartBar
} from '@tabler/icons-react';
import { useQuery } from '@tanstack/react-query';
import { useState, useCallback } from 'react';

import { PageDetail } from '../components/nav/PageDetail';
import { useApi } from '../contexts/ApiContext';
import { apiUrl } from '@lib/functions/Api';
import { StylishText } from '../components/items/StylishText';
import { Boundary } from '../components/Boundary';
import { useMemo } from 'react';
import { KronixStockChart } from '../components/dashboard/widgets/KronixStockChart';
import { KronixLowStockWidget } from '../components/dashboard/widgets/KronixLowStockWidget';
import { KronixOldStockWidget } from '../components/dashboard/widgets/KronixOldStockWidget';
import { KronixSummaryStats } from '../components/dashboard/widgets/KronixSummaryStats';

/**
 * Kronix LIMS Dashboard Page
 * 
 * Provides a comprehensive overview of inventory status including:
 * - Monthly inward/outward transaction trends
 * - Low stock alerts
 * - Old stock identification
 * - Summary statistics
 */
export default function KronixDashboardPage() {
    const api = useApi();
    const [refreshKey, setRefreshKey] = useState(0);

    // Fetch dashboard metrics
    const dashboardQuery = useQuery({
        queryKey: ['kronix-dashboard-metrics', refreshKey],
        queryFn: () => api.get('/api/notifications/dashboard/metrics/').then(res => res.data),
        refetchInterval: 5 * 60 * 1000, // Refresh every 5 minutes
        staleTime: 2 * 60 * 1000, // Consider data stale after 2 minutes
    });

    const handleRefresh = useCallback(() => {
        setRefreshKey(prev => prev + 1);
    }, []);

    const data = dashboardQuery.data;
    const isLoading = dashboardQuery.isLoading;
    const isError = dashboardQuery.isError;

    // Breadcrumb navigation
    const breadcrumbs = useMemo(() => [
        { name: t`Home`, url: '/' },
        { name: t`LIMS Dashboard`, url: '/kronix-dashboard' }
    ], []);

    return (
        <Stack gap="md">
            <PageDetail
                title={t`Kronix LIMS Dashboard`}
                subtitle={t`Laboratory Inventory Management System Overview`}
                breadcrumbs={breadcrumbs}
                actions={[
                    <Tooltip label={t`Refresh Dashboard`} key="refresh">
                        <ActionIcon
                            variant="light"
                            onClick={handleRefresh}
                            loading={isLoading}
                        >
                            <IconRefresh size={16} />
                        </ActionIcon>
                    </Tooltip>
                ]}
            />

            <Boundary label="kronix-dashboard">
                <Grid gutter="md">
                    {/* Summary Statistics Row */}
                    <Grid.Col span={12}>
                        <KronixSummaryStats
                            data={data?.summary_stats}
                            loading={isLoading}
                            error={isError}
                        />
                    </Grid.Col>

                    {/* Charts Row */}
                    <Grid.Col span={{ base: 12, md: 6 }}>
                        <Card withBorder shadow="sm" p="md" h="400">
                            <Group justify="space-between" mb="md">
                                <Group gap="xs">
                                    <IconTrendingUp size={20} color="green" />
                                    <Text fw={600}>{t`Monthly Inward Transactions`}</Text>
                                </Group>
                                <Badge variant="light" color="green">
                                    {data?.monthly_inward?.length || 0} {t`months`}
                                </Badge>
                            </Group>
                            <KronixStockChart
                                data={data?.monthly_inward || []}
                                loading={isLoading}
                                error={isError}
                                type="inward"
                                height={300}
                            />
                        </Card>
                    </Grid.Col>

                    <Grid.Col span={{ base: 12, md: 6 }}>
                        <Card withBorder shadow="sm" p="md" h="400">
                            <Group justify="space-between" mb="md">
                                <Group gap="xs">
                                    <IconTrendingDown size={20} color="red" />
                                    <Text fw={600}>{t`Monthly Outward Transactions`}</Text>
                                </Group>
                                <Badge variant="light" color="red">
                                    {data?.monthly_outward?.length || 0} {t`months`}
                                </Badge>
                            </Group>
                            <KronixStockChart
                                data={data?.monthly_outward || []}
                                loading={isLoading}
                                error={isError}
                                type="outward"
                                height={300}
                            />
                        </Card>
                    </Grid.Col>

                    {/* Alerts Row */}
                    <Grid.Col span={{ base: 12, lg: 6 }}>
                        <Card withBorder shadow="sm" p="md" h="400">
                            <Group justify="space-between" mb="md">
                                <Group gap="xs">
                                    <IconAlertTriangle size={20} color="orange" />
                                    <Text fw={600}>{t`Low Stock Alerts`}</Text>
                                </Group>
                                <Badge variant="light" color="orange">
                                    {data?.low_stock_items?.length || 0} {t`items`}
                                </Badge>
                            </Group>
                            <KronixLowStockWidget
                                data={data?.low_stock_items || []}
                                loading={isLoading}
                                error={isError}
                                height={300}
                            />
                        </Card>
                    </Grid.Col>

                    <Grid.Col span={{ base: 12, lg: 6 }}>
                        <Card withBorder shadow="sm" p="md" h="400">
                            <Group justify="space-between" mb="md">
                                <Group gap="xs">
                                    <IconClock size={20} color="blue" />
                                    <Text fw={600}>{t`Old Stock Items`}</Text>
                                </Group>
                                <Badge variant="light" color="blue">
                                    {data?.old_stock_items?.length || 0} {t`items`}
                                </Badge>
                            </Group>
                            <KronixOldStockWidget
                                data={data?.old_stock_items || []}
                                loading={isLoading}
                                error={isError}
                                height={300}
                            />
                        </Card>
                    </Grid.Col>
                </Grid>
            </Boundary>
        </Stack>
    );
}