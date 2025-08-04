import { t } from '@lingui/core/macro';
import {
    Box,
    Center,
    Loader,
    Text,
    Alert,
    ScrollArea,
    Group,
    Badge,
    ActionIcon,
    Tooltip
} from '@mantine/core';
import {
    IconAlertCircle,
    IconExternalLink,
    IconClock,
    IconArchive
} from '@tabler/icons-react';
import { useMantineTheme } from '@mantine/core';

interface OldStockItem {
    part_id: number;
    part_name: string;
    part_description: string;
    part_ipn: string;
    current_stock: number;
    last_outward_date: string | null;
    days_since_movement: number;
    category_name: string;
    datasheet_link: string;
}

interface KronixOldStockWidgetProps {
    data: OldStockItem[];
    loading: boolean;
    error: boolean;
    height?: number;
}

/**
 * Widget component for displaying old stock items
 */
export function KronixOldStockWidget({
    data,
    loading,
    error,
    height = 300
}: KronixOldStockWidgetProps) {
    const theme = useMantineTheme();

    if (loading) {
        return (
            <Center h={height}>
                <Loader size="md" />
            </Center>
        );
    }

    if (error) {
        return (
            <Center h={height}>
                <Alert icon={<IconAlertCircle size={16} />} color="red" variant="light">
                    {t`Failed to load old stock data`}
                </Alert>
            </Center>
        );
    }

    if (!data || data.length === 0) {
        return (
            <Center h={height}>
                <Box ta="center">
                    <IconArchive size={48} color={theme.colors.gray[4]} />
                    <Text c="dimmed" mt="sm">
                        {t`No old stock items found`}
                    </Text>
                    <Text size="sm" c="dimmed">
                        {t`All parts have recent movement activity`}
                    </Text>
                </Box>
            </Center>
        );
    }

    const getAgeColor = (days: number) => {
        if (days > 365) return 'red';      // Over 1 year
        if (days > 180) return 'orange';   // Over 6 months
        return 'blue';                     // 3-6 months
    };

    const formatLastMovement = (lastDate: string | null, days: number) => {
        if (!lastDate) {
            return t`No movement recorded`;
        }

        const date = new Date(lastDate);
        return date.toLocaleDateString();
    };

    const formatDaysAgo = (days: number) => {
        if (days > 365) {
            const years = Math.floor(days / 365);
            return t`${years} year${years > 1 ? 's' : ''} ago`;
        } else if (days > 30) {
            const months = Math.floor(days / 30);
            return t`${months} month${months > 1 ? 's' : ''} ago`;
        } else {
            return t`${days} day${days > 1 ? 's' : ''} ago`;
        }
    };

    return (
        <ScrollArea h={height}>
            <Box p="xs">
                {data.map((item, index) => (
                    <Box
                        key={item.part_id}
                        p="sm"
                        mb="xs"
                        style={{
                            border: `1px solid ${theme.colors.gray[3]}`,
                            borderRadius: theme.radius.sm,
                            backgroundColor: theme.colors.gray[0],
                        }}
                    >
                        <Group justify="space-between" align="flex-start" mb="xs">
                            <Box flex={1}>
                                <Group gap="xs" mb={4}>
                                    <Text fw={600} size="sm" lineClamp={1}>
                                        {item.part_name}
                                    </Text>
                                    {item.part_ipn && (
                                        <Badge variant="light" size="xs" color="gray">
                                            {item.part_ipn}
                                        </Badge>
                                    )}
                                </Group>

                                <Text size="xs" c="dimmed" lineClamp={2} mb="xs">
                                    {item.part_description}
                                </Text>

                                <Group gap="xs" align="center" mb="xs">
                                    <Badge
                                        variant="light"
                                        color={getAgeColor(item.days_since_movement)}
                                        leftSection={<IconClock size={12} />}
                                    >
                                        {formatDaysAgo(item.days_since_movement)}
                                    </Badge>

                                    <Text size="xs" c="dimmed">
                                        {t`Stock: ${item.current_stock}`}
                                    </Text>

                                    {item.category_name && (
                                        <Badge variant="outline" size="xs" color="blue">
                                            {item.category_name}
                                        </Badge>
                                    )}
                                </Group>

                                <Text size="xs" c="dimmed">
                                    {t`Last movement: ${formatLastMovement(item.last_outward_date, item.days_since_movement)}`}
                                </Text>
                            </Box>

                            <Group gap="xs">
                                {item.datasheet_link && (
                                    <Tooltip label={t`View Datasheet`}>
                                        <ActionIcon
                                            variant="light"
                                            size="sm"
                                            component="a"
                                            href={item.datasheet_link}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                        >
                                            <IconExternalLink size={14} />
                                        </ActionIcon>
                                    </Tooltip>
                                )}
                            </Group>
                        </Group>

                        {/* Age indicator bar */}
                        <Box
                            h={4}
                            style={{
                                backgroundColor: theme.colors.gray[2],
                                borderRadius: theme.radius.sm,
                                overflow: 'hidden',
                            }}
                        >
                            <Box
                                h="100%"
                                w={`${Math.min(100, (item.days_since_movement / 365) * 100)}%`}
                                style={{
                                    backgroundColor: theme.colors[getAgeColor(item.days_since_movement)][6],
                                    transition: 'width 0.3s ease',
                                }}
                            />
                        </Box>
                    </Box>
                ))}
            </Box>
        </ScrollArea>
    );
}