import { t } from '@lingui/core/macro';
import {
    Stack,
    Container,
    Group,
    ActionIcon,
    Tooltip,
    Card,
    Text,
    Badge,
    Grid,
    Paper,
    Center,
    Button,
    Tabs,
    ScrollArea,
    Divider,
    Affix,
    Transition,
    Drawer,
    Switch
} from '@mantine/core';
import {
    IconArrowLeft,
    IconHistory,
    IconPackage,
    IconTrendingUp,
    IconTrendingDown,
    IconClock,
    IconChartBar,
    IconRefresh,
    IconDeviceMobile,
    IconSettings,
    IconEye,
    IconEyeOff,
    IconMaximize,
    IconMinimize
} from '@tabler/icons-react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { useMediaQuery, useViewportSize, useDisclosure, useLocalStorage } from '@mantine/hooks';
import { useMemo } from 'react';

import { PageDetail } from '../components/nav/PageDetail';
import { KronixStockMovementForm } from '../components/forms/KronixStockMovementForm';
import { useApi } from '../contexts/ApiContext';
import { StylishText } from '../components/items/StylishText';
import { Boundary } from '../components/Boundary';

/**
 * Dedicated mobile-optimized stock movement page
 */
export default function KronixStockMovementPage() {
    const navigate = useNavigate();
    const [searchParams] = useSearchParams();
    const api = useApi();
    const isMobile = useMediaQuery('(max-width: 768px)');
    const isTablet = useMediaQuery('(min-width: 769px) and (max-width: 1024px)');
    const { height: viewportHeight, width: viewportWidth } = useViewportSize();

    // Mobile-specific state and settings
    const [mobileSettingsOpened, { open: openMobileSettings, close: closeMobileSettings }] = useDisclosure(false);
    const [showStats, setShowStats] = useLocalStorage({ key: 'mobile-show-stats', defaultValue: true });
    const [compactMode, setCompactMode] = useLocalStorage({ key: 'mobile-compact-mode', defaultValue: false });
    const [showRecentTransactions, setShowRecentTransactions] = useLocalStorage({
        key: 'mobile-show-recent',
        defaultValue: true
    });

    // Get parameters from URL
    const partId = searchParams.get('part') ? parseInt(searchParams.get('part')!) : undefined;
    const movementType = (searchParams.get('type') as 'Inward' | 'Outward') || 'Inward';

    // Fetch recent transactions for quick stats
    const recentTransactionsQuery = useQuery({
        queryKey: ['recent-stock-transactions'],
        queryFn: () => api.get('/api/stock/transaction/', {
            params: {
                limit: 10,
                ordering: '-transaction_date'
            }
        }).then(res => res.data),
    });

    // Fetch quick stats
    const quickStatsQuery = useQuery({
        queryKey: ['stock-movement-stats'],
        queryFn: () => api.get('/api/notifications/dashboard/metrics/').then(res => res.data),
    });

    const handleGoBack = () => {
        navigate(-1);
    };

    const handleRefresh = () => {
        quickStatsQuery.refetch();
        recentTransactionsQuery.refetch();
    };

    const recentTransactions = recentTransactionsQuery.data?.results || [];
    const stats = quickStatsQuery.data?.summary_stats;

    // Breadcrumb navigation
    const breadcrumbs = useMemo(() => [
        { name: t`Home`, url: '/' },
        { name: t`Stock`, url: '/stock' },
        { name: t`Stock Movement`, url: '/stock/movement' }
    ], []);

    return (
        <>
            {/* Mobile Settings Drawer */}
            <Drawer
                opened={mobileSettingsOpened}
                onClose={closeMobileSettings}
                title={t`Mobile Settings`}
                position="right"
                size={isMobile ? '80%' : 'sm'}
            >
                <Stack gap="md">
                    <Switch
                        label={t`Show Statistics`}
                        description={t`Display quick stats at the top`}
                        checked={showStats}
                        onChange={(event) => setShowStats(event.currentTarget.checked)}
                    />
                    <Switch
                        label={t`Compact Mode`}
                        description={t`Use smaller spacing and components`}
                        checked={compactMode}
                        onChange={(event) => setCompactMode(event.currentTarget.checked)}
                    />
                    <Switch
                        label={t`Show Recent Transactions`}
                        description={t`Display recent transaction history`}
                        checked={showRecentTransactions}
                        onChange={(event) => setShowRecentTransactions(event.currentTarget.checked)}
                    />
                    <Divider />
                    <Text size="sm" c="dimmed">
                        {t`Screen: ${viewportWidth}x${viewportHeight}`}
                    </Text>
                    <Text size="sm" c="dimmed">
                        {t`Device: ${isMobile ? 'Mobile' : isTablet ? 'Tablet' : 'Desktop'}`}
                    </Text>
                </Stack>
            </Drawer>

            <Container size="md" p={isMobile ? (compactMode ? 'xs' : 'sm') : 'md'}>
                <Stack gap={isMobile ? (compactMode ? 'xs' : 'sm') : 'md'}>
                    <PageDetail
                        title={t`Stock Movement`}
                        subtitle={t`Record inventory transactions`}
                        breadcrumbs={breadcrumbs}
                        actions={[
                            ...(isMobile ? [
                                <Tooltip label={t`Mobile Settings`} key="mobile-settings">
                                    <ActionIcon
                                        variant="light"
                                        color="grape"
                                        onClick={openMobileSettings}
                                    >
                                        <IconSettings size={16} />
                                    </ActionIcon>
                                </Tooltip>
                            ] : []),
                            <Tooltip label={t`Refresh Data`} key="refresh">
                                <ActionIcon
                                    variant="light"
                                    color="blue"
                                    onClick={handleRefresh}
                                    loading={quickStatsQuery.isFetching || recentTransactionsQuery.isFetching}
                                >
                                    <IconRefresh size={16} />
                                </ActionIcon>
                            </Tooltip>,
                            <Tooltip label={t`Go Back`} key="back">
                                <ActionIcon
                                    variant="light"
                                    onClick={handleGoBack}
                                >
                                    <IconArrowLeft size={16} />
                                </ActionIcon>
                            </Tooltip>
                        ]}
                    />

                    <Boundary label="kronix-stock-movement-page">
                        {/* Quick Stats (Mobile-optimized) */}
                        {stats && showStats && (
                            <Transition
                                mounted={showStats}
                                transition="slide-down"
                                duration={200}
                                timingFunction="ease"
                            >
                                {(styles) => (
                                    <div style={styles}>
                                        <Grid gutter={isMobile ? (compactMode ? 'xs' : 'sm') : 'sm'}>
                                            <Grid.Col span={isMobile ? 6 : 3}>
                                                <Paper
                                                    withBorder
                                                    p={compactMode ? 'xs' : 'sm'}
                                                    ta="center"
                                                    style={{
                                                        minHeight: isMobile && compactMode ? '80px' : '100px',
                                                        cursor: isMobile ? 'pointer' : 'default'
                                                    }}
                                                >
                                                    <Group justify="center" gap="xs" mb={compactMode ? 2 : 4}>
                                                        <IconTrendingUp size={compactMode ? 14 : 16} color="green" />
                                                        <Text size="xs" c="dimmed" fw={500}>
                                                            {t`Recent Activity`}
                                                        </Text>
                                                    </Group>
                                                    <Text size={isMobile ? (compactMode ? 'md' : 'lg') : 'xl'} fw={700}>
                                                        {stats.recent_transactions_30d}
                                                    </Text>
                                                    <Text size="xs" c="dimmed">
                                                        {t`Last 30 days`}
                                                    </Text>
                                                </Paper>
                                            </Grid.Col>

                                            <Grid.Col span={isMobile ? 6 : 3}>
                                                <Paper
                                                    withBorder
                                                    p={compactMode ? 'xs' : 'sm'}
                                                    ta="center"
                                                    style={{
                                                        minHeight: isMobile && compactMode ? '80px' : '100px',
                                                        cursor: isMobile ? 'pointer' : 'default'
                                                    }}
                                                >
                                                    <Group justify="center" gap="xs" mb={compactMode ? 2 : 4}>
                                                        <IconPackage size={compactMode ? 14 : 16} color="blue" />
                                                        <Text size="xs" c="dimmed" fw={500}>
                                                            {t`Active Parts`}
                                                        </Text>
                                                    </Group>
                                                    <Text size={isMobile ? (compactMode ? 'md' : 'lg') : 'xl'} fw={700}>
                                                        {stats.total_active_parts}
                                                    </Text>
                                                    <Text size="xs" c="dimmed">
                                                        {t`In inventory`}
                                                    </Text>
                                                </Paper>
                                            </Grid.Col>

                                            <Grid.Col span={isMobile ? 6 : 3}>
                                                <Paper
                                                    withBorder
                                                    p={compactMode ? 'xs' : 'sm'}
                                                    ta="center"
                                                    style={{
                                                        minHeight: isMobile && compactMode ? '80px' : '100px',
                                                        cursor: isMobile ? 'pointer' : 'default'
                                                    }}
                                                >
                                                    <Group justify="center" gap="xs" mb={compactMode ? 2 : 4}>
                                                        <IconTrendingDown size={compactMode ? 14 : 16} color="orange" />
                                                        <Text size="xs" c="dimmed" fw={500}>
                                                            {t`Low Stock`}
                                                        </Text>
                                                    </Group>
                                                    <Text size={isMobile ? (compactMode ? 'md' : 'lg') : 'xl'} fw={700} c="orange">
                                                        {stats.low_stock_count}
                                                    </Text>
                                                    <Text size="xs" c="dimmed">
                                                        {t`Need attention`}
                                                    </Text>
                                                </Paper>
                                            </Grid.Col>

                                            <Grid.Col span={isMobile ? 6 : 3}>
                                                <Paper
                                                    withBorder
                                                    p={compactMode ? 'xs' : 'sm'}
                                                    ta="center"
                                                    style={{
                                                        minHeight: isMobile && compactMode ? '80px' : '100px',
                                                        cursor: isMobile ? 'pointer' : 'default'
                                                    }}
                                                >
                                                    <Group justify="center" gap="xs" mb={compactMode ? 2 : 4}>
                                                        <IconClock size={compactMode ? 14 : 16} color="blue" />
                                                        <Text size="xs" c="dimmed" fw={500}>
                                                            {t`Old Stock`}
                                                        </Text>
                                                    </Group>
                                                    <Text size={isMobile ? (compactMode ? 'md' : 'lg') : 'xl'} fw={700} c="blue">
                                                        {stats.old_stock_count}
                                                    </Text>
                                                    <Text size="xs" c="dimmed">
                                                        {t`90+ days`}
                                                    </Text>
                                                </Paper>
                                            </Grid.Col>
                                        </Grid>
                                    </div>
                                )}
                            </Transition>
                        )}

                        {/* Main Form */}
                        <KronixStockMovementForm
                            initialPartId={partId}
                            movementType={movementType}
                            onSuccess={() => {
                                // Refresh stats after successful movement
                                quickStatsQuery.refetch();
                                recentTransactionsQuery.refetch();
                            }}
                            compact={isMobile && compactMode}
                        />

                        {/* Recent Transactions */}
                        {recentTransactions.length > 0 && showRecentTransactions && (
                            <Transition
                                mounted={showRecentTransactions}
                                transition="slide-up"
                                duration={200}
                                timingFunction="ease"
                            >
                                {(styles) => (
                                    <div style={styles}>
                                        <Card withBorder shadow="sm" p={isMobile ? (compactMode ? 'xs' : 'sm') : 'md'}>
                                            <Group justify="space-between" mb={compactMode ? 'xs' : 'md'}>
                                                <Group gap="xs">
                                                    <IconHistory size={compactMode ? 16 : 20} />
                                                    <StylishText size={isMobile ? (compactMode ? 'sm' : 'md') : 'lg'}>
                                                        {t`Recent Transactions`}
                                                    </StylishText>
                                                </Group>
                                                <Badge variant="light" color="blue" size={compactMode ? 'xs' : 'sm'}>
                                                    {recentTransactions.length}
                                                </Badge>
                                            </Group>

                                            {/* Mobile: Scrollable transaction list */}
                                            {isMobile ? (
                                                <ScrollArea h={Math.min(300, viewportHeight * 0.3)}>
                                                    <Stack gap="xs">
                                                        {recentTransactions.slice(0, 10).map((transaction: any) => (
                                                            <Paper
                                                                key={transaction.id}
                                                                withBorder
                                                                p="sm"
                                                                bg="gray.0"
                                                                style={{
                                                                    cursor: 'pointer',
                                                                    transition: 'all 0.2s ease'
                                                                }}
                                                                onClick={() => {
                                                                    // Show transaction details on tap
                                                                    // This could open a modal or navigate to details
                                                                }}
                                                            >
                                                                <Group justify="space-between" align="flex-start" wrap="nowrap">
                                                                    <Group gap="sm" flex={1}>
                                                                        {transaction.movement_type === 'Inward' ? (
                                                                            <IconTrendingUp size={18} color="green" />
                                                                        ) : (
                                                                            <IconTrendingDown size={18} color="red" />
                                                                        )}
                                                                        <Stack gap={2} flex={1}>
                                                                            <Text size="sm" fw={500} lineClamp={1}>
                                                                                {transaction.part_detail?.name || 'Unknown Part'}
                                                                            </Text>
                                                                            <Text size="xs" c="dimmed" lineClamp={1}>
                                                                                {transaction.reason_project || t`No reason provided`}
                                                                            </Text>
                                                                        </Stack>
                                                                    </Group>
                                                                    <Stack gap={2} align="flex-end">
                                                                        <Badge
                                                                            variant="light"
                                                                            color={transaction.movement_type === 'Inward' ? 'green' : 'red'}
                                                                            size="sm"
                                                                        >
                                                                            {transaction.movement_type === 'Inward' ? '+' : '-'}{transaction.quantity_changed}
                                                                        </Badge>
                                                                        <Text size="xs" c="dimmed">
                                                                            {new Date(transaction.transaction_date).toLocaleDateString()}
                                                                        </Text>
                                                                    </Stack>
                                                                </Group>
                                                            </Paper>
                                                        ))}
                                                    </Stack>
                                                </ScrollArea>
                                            ) : (
                                                <Stack gap="xs">
                                                    {recentTransactions.slice(0, 5).map((transaction: any) => (
                                                        <Paper key={transaction.id} withBorder p="xs" bg="gray.0">
                                                            <Group justify="space-between" align="flex-start" wrap="nowrap">
                                                                <Group gap="xs" flex={1}>
                                                                    {transaction.movement_type === 'Inward' ? (
                                                                        <IconTrendingUp size={16} color="green" />
                                                                    ) : (
                                                                        <IconTrendingDown size={16} color="red" />
                                                                    )}
                                                                    <Stack gap={2} flex={1}>
                                                                        <Text size="sm" fw={500} lineClamp={1}>
                                                                            {transaction.part_detail?.name || 'Unknown Part'}
                                                                        </Text>
                                                                        <Text size="xs" c="dimmed">
                                                                            {transaction.reason_project}
                                                                        </Text>
                                                                    </Stack>
                                                                </Group>
                                                                <Stack gap={2} align="flex-end">
                                                                    <Badge
                                                                        variant="light"
                                                                        color={transaction.movement_type === 'Inward' ? 'green' : 'red'}
                                                                        size="xs"
                                                                    >
                                                                        {transaction.movement_type === 'Inward' ? '+' : '-'}{transaction.quantity_changed}
                                                                    </Badge>
                                                                    <Text size="xs" c="dimmed">
                                                                        {new Date(transaction.transaction_date).toLocaleDateString()}
                                                                    </Text>
                                                                </Stack>
                                                            </Group>
                                                        </Paper>
                                                    ))}
                                                </Stack>
                                            )}
                                        </Card>
                                    </div>
                                )}
                            </Transition>
                        )}
                    </Boundary>
                </Stack>
            </Container>
        </>
    );
}