import { t } from '@lingui/core/macro';
import {
    ActionIcon,
    Alert,
    Badge,
    Box,
    Button,
    Card,
    Center,
    Divider,
    Group,
    Indicator,
    Loader,
    Menu,
    Paper,
    ScrollArea,
    Stack,
    Text,
    Tooltip,
    UnstyledButton
} from '@mantine/core';
import {
    IconBell,
    IconBellCheck,
    IconBellExclamation,
    IconCheck,
    IconCircleCheck,
    IconClock,
    IconDots,
    IconExclamationCircle,
    IconExternalLink,
    IconRefresh,
    IconTrash,
    IconX
} from '@tabler/icons-react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useCallback, useMemo, useState } from 'react';
import { useMantineTheme } from '@mantine/core';

import { useApi } from '../../contexts/ApiContext';
import { apiUrl } from '@lib/functions/Api';
import { StylishText } from '../items/StylishText';
import { Boundary } from '../Boundary';

interface NotificationItem {
    id: number;
    alert_type: string;
    alert_type_display: string;
    severity: string;
    severity_display: string;
    message: string;
    created_date: string;
    is_read: boolean;
    part?: {
        id: number;
        name: string;
        description: string;
    };
    part_detail?: any;
    user_detail?: any;
    age_in_days: number;
    is_critical: boolean;
    is_part_related: boolean;
}

interface KronixNotificationPanelProps {
    maxHeight?: number;
    showHeader?: boolean;
    compact?: boolean;
    autoRefresh?: boolean;
    refreshInterval?: number;
}

/**
 * Individual notification item component
 */
function NotificationItem({
    notification,
    onMarkRead,
    onDismiss,
    compact = false
}: {
    notification: NotificationItem;
    onMarkRead: (id: number) => void;
    onDismiss: (id: number) => void;
    compact?: boolean;
}) {
    const theme = useMantineTheme();

    const getSeverityColor = (severity: string) => {
        switch (severity) {
            case 'critical':
                return 'red';
            case 'high':
                return 'orange';
            case 'medium':
                return 'yellow';
            case 'low':
                return 'blue';
            default:
                return 'gray';
        }
    };

    const getAlertIcon = (alertType: string) => {
        switch (alertType) {
            case 'low_stock':
                return <IconExclamationCircle size={16} />;
            case 'old_stock':
                return <IconClock size={16} />;
            case 'system':
                return <IconBell size={16} />;
            default:
                return <IconBell size={16} />;
        }
    };

    const formatDate = (dateString: string) => {
        const date = new Date(dateString);
        const now = new Date();
        const diffInHours = Math.floor((now.getTime() - date.getTime()) / (1000 * 60 * 60));

        if (diffInHours < 1) {
            return t`Just now`;
        } else if (diffInHours < 24) {
            return t`${diffInHours}h ago`;
        } else {
            const diffInDays = Math.floor(diffInHours / 24);
            return t`${diffInDays}d ago`;
        }
    };

    return (
        <Paper
            p={compact ? 'xs' : 'sm'}
            withBorder
            style={{
                borderLeft: `4px solid ${theme.colors[getSeverityColor(notification.severity)][6]}`,
                backgroundColor: notification.is_read ? theme.colors.gray[0] : theme.colors.gray[1],
                opacity: notification.is_read ? 0.7 : 1,
            }}
        >
            <Group justify="space-between" align="flex-start" wrap="nowrap">
                <Box flex={1}>
                    <Group gap="xs" mb={compact ? 4 : 8}>
                        {getAlertIcon(notification.alert_type)}
                        <Badge
                            variant="light"
                            color={getSeverityColor(notification.severity)}
                            size={compact ? 'xs' : 'sm'}
                        >
                            {notification.severity_display}
                        </Badge>
                        <Badge variant="outline" size={compact ? 'xs' : 'sm'}>
                            {notification.alert_type_display}
                        </Badge>
                        <Text size="xs" c="dimmed">
                            {formatDate(notification.created_date)}
                        </Text>
                    </Group>

                    <Text
                        size={compact ? 'xs' : 'sm'}
                        fw={notification.is_read ? 400 : 600}
                        lineClamp={compact ? 2 : 3}
                        mb={compact ? 4 : 8}
                    >
                        {notification.message}
                    </Text>

                    {notification.part_detail && (
                        <Group gap="xs">
                            <Text size="xs" c="dimmed">
                                {t`Part:`}
                            </Text>
                            <Text size="xs" fw={500}>
                                {notification.part_detail.name}
                            </Text>
                            {notification.part_detail.IPN && (
                                <Badge variant="light" size="xs" color="blue">
                                    {notification.part_detail.IPN}
                                </Badge>
                            )}
                        </Group>
                    )}
                </Box>

                <Group gap="xs">
                    {!notification.is_read && (
                        <Tooltip label={t`Mark as read`}>
                            <ActionIcon
                                variant="light"
                                color="green"
                                size="sm"
                                onClick={() => onMarkRead(notification.id)}
                            >
                                <IconCheck size={14} />
                            </ActionIcon>
                        </Tooltip>
                    )}

                    <Menu position="bottom-end" withinPortal>
                        <Menu.Target>
                            <ActionIcon variant="light" size="sm">
                                <IconDots size={14} />
                            </ActionIcon>
                        </Menu.Target>
                        <Menu.Dropdown>
                            {!notification.is_read && (
                                <Menu.Item
                                    leftSection={<IconCircleCheck size={16} />}
                                    onClick={() => onMarkRead(notification.id)}
                                >
                                    {t`Mark as read`}
                                </Menu.Item>
                            )}
                            {notification.part_detail?.datasheet_link && (
                                <Menu.Item
                                    leftSection={<IconExternalLink size={16} />}
                                    component="a"
                                    href={notification.part_detail.datasheet_link}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                >
                                    {t`View Datasheet`}
                                </Menu.Item>
                            )}
                            <Menu.Divider />
                            <Menu.Item
                                leftSection={<IconTrash size={16} />}
                                color="red"
                                onClick={() => onDismiss(notification.id)}
                            >
                                {t`Dismiss`}
                            </Menu.Item>
                        </Menu.Dropdown>
                    </Menu>
                </Group>
            </Group>
        </Paper>
    );
}

/**
 * Main Kronix Notification Panel Component
 */
export function KronixNotificationPanel({
    maxHeight = 400,
    showHeader = true,
    compact = false,
    autoRefresh = true,
    refreshInterval = 30000 // 30 seconds
}: KronixNotificationPanelProps) {
    const api = useApi();
    const queryClient = useQueryClient();
    const theme = useMantineTheme();
    const [filter, setFilter] = useState<'all' | 'unread' | 'critical'>('unread');

    // Fetch notifications
    const notificationsQuery = useQuery({
        queryKey: ['kronix-notifications', filter],
        queryFn: () => {
            const params: any = { ordering: '-created_date', limit: 50 };

            if (filter === 'unread') {
                params.is_read = false;
            } else if (filter === 'critical') {
                params.severity = 'critical';
            }

            return api.get('/api/notifications/notifications/', { params }).then(res => res.data);
        },
        refetchInterval: autoRefresh ? refreshInterval : false,
        staleTime: 10000, // Consider data stale after 10 seconds
    });

    // Fetch unread count for badge
    const unreadCountQuery = useQuery({
        queryKey: ['kronix-notifications-unread-count'],
        queryFn: () => api.get('/api/notifications/notifications/unread-count/').then(res => res.data),
        refetchInterval: autoRefresh ? refreshInterval : false,
    });

    // Mark notification as read mutation
    const markReadMutation = useMutation({
        mutationFn: (notificationIds: number[]) =>
            api.post('/api/notifications/notifications/mark-read/', {
                notification_ids: notificationIds
            }),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['kronix-notifications'] });
            queryClient.invalidateQueries({ queryKey: ['kronix-notifications-unread-count'] });
        },
    });

    // Dismiss notification mutation
    const dismissMutation = useMutation({
        mutationFn: (notificationId: number) =>
            api.post(`/api/notifications/notifications/${notificationId}/dismiss/`),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['kronix-notifications'] });
            queryClient.invalidateQueries({ queryKey: ['kronix-notifications-unread-count'] });
        },
    });

    // Mark all as read mutation
    const markAllReadMutation = useMutation({
        mutationFn: () => api.post('/api/notifications/notifications/mark-all-read/'),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['kronix-notifications'] });
            queryClient.invalidateQueries({ queryKey: ['kronix-notifications-unread-count'] });
        },
    });

    const handleMarkRead = useCallback((id: number) => {
        markReadMutation.mutate([id]);
    }, [markReadMutation]);

    const handleDismiss = useCallback((id: number) => {
        dismissMutation.mutate(id);
    }, [dismissMutation]);

    const handleMarkAllRead = useCallback(() => {
        markAllReadMutation.mutate();
    }, [markAllReadMutation]);

    const handleRefresh = useCallback(() => {
        notificationsQuery.refetch();
        unreadCountQuery.refetch();
    }, [notificationsQuery, unreadCountQuery]);

    const notifications = notificationsQuery.data?.results || [];
    const unreadCount = unreadCountQuery.data?.unread_count || 0;

    const filterButtons = useMemo(() => [
        { key: 'unread', label: t`Unread`, count: unreadCount },
        { key: 'all', label: t`All`, count: notificationsQuery.data?.count || 0 },
        { key: 'critical', label: t`Critical`, count: notifications.filter((n: NotificationItem) => n.severity === 'critical').length }
    ], [unreadCount, notificationsQuery.data?.count, notifications]);

    return (
        <Boundary label="kronix-notification-panel">
            <Card withBorder shadow="sm" p={compact ? 'xs' : 'md'}>
                {showHeader && (
                    <>
                        <Group justify="space-between" mb="md">
                            <Group gap="xs">
                                <Indicator
                                    inline
                                    label={unreadCount}
                                    size={16}
                                    disabled={unreadCount === 0}
                                    color="red"
                                >
                                    <IconBellExclamation size={20} />
                                </Indicator>
                                <StylishText size={compact ? 'md' : 'lg'}>
                                    {t`Notifications`}
                                </StylishText>
                            </Group>

                            <Group gap="xs">
                                <Tooltip label={t`Refresh`}>
                                    <ActionIcon
                                        variant="light"
                                        onClick={handleRefresh}
                                        loading={notificationsQuery.isFetching}
                                    >
                                        <IconRefresh size={16} />
                                    </ActionIcon>
                                </Tooltip>

                                {unreadCount > 0 && (
                                    <Tooltip label={t`Mark all as read`}>
                                        <ActionIcon
                                            variant="light"
                                            color="green"
                                            onClick={handleMarkAllRead}
                                            loading={markAllReadMutation.isPending}
                                        >
                                            <IconBellCheck size={16} />
                                        </ActionIcon>
                                    </Tooltip>
                                )}
                            </Group>
                        </Group>

                        {/* Filter buttons */}
                        <Group gap="xs" mb="md">
                            {filterButtons.map((btn) => (
                                <Button
                                    key={btn.key}
                                    variant={filter === btn.key ? 'filled' : 'light'}
                                    size={compact ? 'xs' : 'sm'}
                                    onClick={() => setFilter(btn.key as any)}
                                    rightSection={
                                        <Badge variant="white" size="xs">
                                            {btn.count}
                                        </Badge>
                                    }
                                >
                                    {btn.label}
                                </Button>
                            ))}
                        </Group>

                        <Divider mb="md" />
                    </>
                )}

                <ScrollArea h={maxHeight}>
                    {notificationsQuery.isLoading && (
                        <Center h={200}>
                            <Loader size="md" />
                        </Center>
                    )}

                    {notificationsQuery.isError && (
                        <Alert
                            icon={<IconExclamationCircle size={16} />}
                            color="red"
                            variant="light"
                        >
                            {t`Failed to load notifications`}
                        </Alert>
                    )}

                    {!notificationsQuery.isLoading && !notificationsQuery.isError && notifications.length === 0 && (
                        <Center h={200}>
                            <Stack align="center" gap="md">
                                <IconBellCheck size={48} color={theme.colors.gray[4]} />
                                <Text c="dimmed" ta="center">
                                    {filter === 'unread'
                                        ? t`No unread notifications`
                                        : filter === 'critical'
                                            ? t`No critical notifications`
                                            : t`No notifications found`
                                    }
                                </Text>
                                <Text size="sm" c="dimmed" ta="center">
                                    {t`You're all caught up!`}
                                </Text>
                            </Stack>
                        </Center>
                    )}

                    {notifications.length > 0 && (
                        <Stack gap={compact ? 'xs' : 'sm'}>
                            {notifications.map((notification: NotificationItem) => (
                                <NotificationItem
                                    key={notification.id}
                                    notification={notification}
                                    onMarkRead={handleMarkRead}
                                    onDismiss={handleDismiss}
                                    compact={compact}
                                />
                            ))}
                        </Stack>
                    )}
                </ScrollArea>
            </Card>
        </Boundary>
    );
}

/**
 * Compact notification badge component for header/navigation
 */
export function KronixNotificationBadge({
    onClick,
    size = 'md'
}: {
    onClick?: () => void;
    size?: 'sm' | 'md' | 'lg';
}) {
    const api = useApi();

    const unreadCountQuery = useQuery({
        queryKey: ['kronix-notifications-badge-count'],
        queryFn: () => api.get('/api/notifications/notifications/unread-count/').then(res => res.data),
        refetchInterval: 30000, // Refresh every 30 seconds
    });

    const unreadCount = unreadCountQuery.data?.unread_count || 0;

    return (
        <Tooltip label={t`View notifications`}>
            <UnstyledButton onClick={onClick}>
                <Indicator
                    inline
                    label={unreadCount}
                    size={16}
                    disabled={unreadCount === 0}
                    color="red"
                >
                    <ActionIcon variant="light" size={size}>
                        <IconBell size={size === 'sm' ? 16 : size === 'lg' ? 24 : 20} />
                    </ActionIcon>
                </Indicator>
            </UnstyledButton>
        </Tooltip>
    );
}