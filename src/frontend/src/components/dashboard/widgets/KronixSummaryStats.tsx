import { t } from '@lingui/core/macro';
import {
    Box,
    Center,
    Loader,
    Text,
    Alert,
    Grid,
    Card,
    Group,
    RingProgress,
    ThemeIcon
} from '@mantine/core';
import {
    IconAlertCircle,
    IconPackage,
    IconTrendingUp,
    IconAlertTriangle,
    IconClock,
    IconChartBar
} from '@tabler/icons-react';
import { useMantineTheme } from '@mantine/core';

interface SummaryStats {
    total_active_parts: number;
    low_stock_count: number;
    old_stock_count: number;
    total_transactions: number;
    recent_transactions_30d: number;
    low_stock_percentage: number;
    old_stock_percentage: number;
}

interface KronixSummaryStatsProps {
    data?: SummaryStats;
    loading: boolean;
    error: boolean;
}

/**
 * Widget component for displaying summary statistics
 */
export function KronixSummaryStats({
    data,
    loading,
    error
}: KronixSummaryStatsProps) {
    const theme = useMantineTheme();

    if (loading) {
        return (
            <Center h={120}>
                <Loader size="md" />
            </Center>
        );
    }

    if (error) {
        return (
            <Alert icon={<IconAlertCircle size={16} />} color="red" variant="light">
                {t`Failed to load summary statistics`}
            </Alert>
        );
    }

    if (!data) {
        return (
            <Alert icon={<IconAlertCircle size={16} />} color="gray" variant="light">
                {t`No summary data available`}
            </Alert>
        );
    }

    const statCards = [
        {
            title: t`Total Active Parts`,
            value: data.total_active_parts,
            icon: IconPackage,
            color: 'blue',
            description: t`Components in inventory`
        },
        {
            title: t`Low Stock Items`,
            value: data.low_stock_count,
            percentage: data.low_stock_percentage,
            icon: IconAlertTriangle,
            color: 'orange',
            description: t`Below critical threshold`
        },
        {
            title: t`Old Stock Items`,
            value: data.old_stock_count,
            percentage: data.old_stock_percentage,
            icon: IconClock,
            color: 'blue',
            description: t`No movement in 90+ days`
        },
        {
            title: t`Total Transactions`,
            value: data.total_transactions,
            icon: IconChartBar,
            color: 'green',
            description: t`All time movements`
        },
        {
            title: t`Recent Activity`,
            value: data.recent_transactions_30d,
            icon: IconTrendingUp,
            color: 'teal',
            description: t`Transactions in last 30 days`
        }
    ];

    return (
        <Grid gutter="md">
            {statCards.map((stat, index) => (
                <Grid.Col key={index} span={{ base: 12, xs: 6, sm: 4, lg: 2.4 }}>
                    <Card withBorder shadow="sm" p="md" h="120">
                        <Group justify="space-between" align="flex-start" h="100%">
                            <Box flex={1}>
                                <Group gap="xs" mb="xs">
                                    <ThemeIcon
                                        variant="light"
                                        color={stat.color}
                                        size="sm"
                                    >
                                        <stat.icon size={16} />
                                    </ThemeIcon>
                                    <Text size="xs" c="dimmed" fw={500}>
                                        {stat.title}
                                    </Text>
                                </Group>

                                <Text size="xl" fw={700} mb={4}>
                                    {stat.value.toLocaleString()}
                                </Text>

                                <Text size="xs" c="dimmed" lineClamp={2}>
                                    {stat.description}
                                </Text>
                            </Box>

                            {stat.percentage !== undefined && (
                                <RingProgress
                                    size={50}
                                    thickness={4}
                                    sections={[
                                        {
                                            value: Math.min(stat.percentage, 100),
                                            color: stat.percentage > 20 ? 'red' : stat.percentage > 10 ? 'orange' : 'green'
                                        }
                                    ]}
                                    label={
                                        <Text size="xs" ta="center" fw={600}>
                                            {stat.percentage.toFixed(1)}%
                                        </Text>
                                    }
                                />
                            )}
                        </Group>
                    </Card>
                </Grid.Col>
            ))}
        </Grid>
    );
}