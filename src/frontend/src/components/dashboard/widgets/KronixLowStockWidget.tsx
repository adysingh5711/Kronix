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
    Tooltip,
    Anchor
} from '@mantine/core';
import {
    IconAlertCircle,
    IconExternalLink,
    IconAlertTriangle,
    IconPackage
} from '@tabler/icons-react';
import { useMantineTheme } from '@mantine/core';

interface LowStockItem {
    part_id: number;
    part_name: string;
    part_description: string;
    part_ipn: string;
    current_stock: number;
    critical_threshold: number;
    stock_deficit: number;
    category_name: string;
    datasheet_link: string;
}

interface KronixLowStockWidgetProps {
    data: LowStockItem[];
    loading: boolean;
    error: boolean;
    height?: number;
}

/**
 * Widget component for displaying low stock alerts
 */
export function KronixLowStockWidget({
    data,
    loading,
    error,
    height = 300
}: KronixLowStockWidgetProps) {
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
                    {t`Failed to load low stock data`}
                </Alert>
            </Center>
        );
    }

    if (!data || data.length === 0) {
        return (
            <Center h={height}>
                <Box ta="center">
                    <IconPackage size={48} color={theme.colors.gray[4]} />
                    <Text c="dimmed" mt="sm">
                        {t`No low stock items found`}
                    </Text>
                    <Text size="sm" c="dimmed">
                        {t`All parts are above their critical thresholds`}
                    </Text>
                </Box>
            </Center>
        );
    }

    const getSeverityColor = (deficit: number) => {
        if (deficit > 50) return 'red';
        if (deficit > 20) return 'orange';
        return 'yellow';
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

                                <Group gap="xs" align="center">
                                    <Badge
                                        variant="light"
                                        color={getSeverityColor(item.stock_deficit)}
                                        leftSection={<IconAlertTriangle size={12} />}
                                    >
                                        {t`${item.stock_deficit} short`}
                                    </Badge>

                                    <Text size="xs" c="dimmed">
                                        {t`${item.current_stock} / ${item.critical_threshold}`}
                                    </Text>

                                    {item.category_name && (
                                        <Badge variant="outline" size="xs" color="blue">
                                            {item.category_name}
                                        </Badge>
                                    )}
                                </Group>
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

                        {/* Progress bar showing stock level */}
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
                                w={`${Math.max(5, (item.current_stock / item.critical_threshold) * 100)}%`}
                                style={{
                                    backgroundColor: theme.colors[getSeverityColor(item.stock_deficit)][6],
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