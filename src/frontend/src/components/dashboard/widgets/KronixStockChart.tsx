import { t } from '@lingui/core/macro';
import { Box, Center, Loader, Text, Alert } from '@mantine/core';
import { IconAlertCircle } from '@tabler/icons-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar } from 'recharts';
import { useMantineTheme } from '@mantine/core';

interface StockChartData {
    month: string;
    month_name: string;
    count: number;
    quantity: number;
}

interface KronixStockChartProps {
    data: StockChartData[];
    loading: boolean;
    error: boolean;
    type: 'inward' | 'outward';
    height?: number;
}

/**
 * Chart component for displaying monthly stock transaction data
 */
export function KronixStockChart({
    data,
    loading,
    error,
    type,
    height = 300
}: KronixStockChartProps) {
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
                    {t`Failed to load chart data`}
                </Alert>
            </Center>
        );
    }

    if (!data || data.length === 0) {
        return (
            <Center h={height}>
                <Text c="dimmed">{t`No data available`}</Text>
            </Center>
        );
    }

    const chartColor = type === 'inward' ? theme.colors.green[6] : theme.colors.red[6];
    const fillColor = type === 'inward' ? theme.colors.green[1] : theme.colors.red[1];

    // Custom tooltip formatter
    const CustomTooltip = ({ active, payload, label }: any) => {
        if (active && payload && payload.length) {
            const data = payload[0].payload;
            return (
                <Box
                    p="xs"
                    style={{
                        backgroundColor: theme.colors.gray[0],
                        border: `1px solid ${theme.colors.gray[3]}`,
                        borderRadius: theme.radius.sm,
                        boxShadow: theme.shadows.sm,
                    }}
                >
                    <Text size="sm" fw={600} mb={4}>
                        {data.month_name}
                    </Text>
                    <Text size="sm">
                        {t`Transactions`}: {data.count}
                    </Text>
                    <Text size="sm">
                        {t`Total Quantity`}: {data.quantity}
                    </Text>
                </Box>
            );
        }
        return null;
    };

    return (
        <Box h={height}>
            <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke={theme.colors.gray[3]} />
                    <XAxis
                        dataKey="month_name"
                        tick={{ fontSize: 12 }}
                        angle={-45}
                        textAnchor="end"
                        height={60}
                    />
                    <YAxis
                        tick={{ fontSize: 12 }}
                        label={{
                            value: t`Quantity`,
                            angle: -90,
                            position: 'insideLeft',
                            style: { textAnchor: 'middle' }
                        }}
                    />
                    <Tooltip content={<CustomTooltip />} />
                    <Bar
                        dataKey="quantity"
                        fill={chartColor}
                        stroke={chartColor}
                        strokeWidth={1}
                        radius={[2, 2, 0, 0]}
                    />
                </BarChart>
            </ResponsiveContainer>
        </Box>
    );
}