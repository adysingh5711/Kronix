import { t } from '@lingui/core/macro';
import {
    Drawer,
    Group,
    ActionIcon,
    Tooltip,
    Stack,
    Divider
} from '@mantine/core';
import { IconX, IconBellCheck } from '@tabler/icons-react';
import { useMediaQuery } from '@mantine/hooks';

import { StylishText } from '../items/StylishText';
import { KronixNotificationPanel } from './KronixNotificationPanel';

interface KronixNotificationDrawerProps {
    opened: boolean;
    onClose: () => void;
}

/**
 * Mobile-optimized notification drawer component
 */
export function KronixNotificationDrawer({
    opened,
    onClose
}: KronixNotificationDrawerProps) {
    const isMobile = useMediaQuery('(max-width: 768px)');

    return (
        <Drawer
            opened={opened}
            onClose={onClose}
            position="right"
            size={isMobile ? '100%' : 'md'}
            withCloseButton={false}
            styles={{
                header: {
                    width: '100%'
                },
                title: {
                    width: '100%'
                },
                body: {
                    padding: 0
                }
            }}
            title={
                <Group justify="space-between" wrap="nowrap" p="md">
                    <StylishText size="lg">{t`Notifications`}</StylishText>
                    <Group gap="xs">
                        <Tooltip label={t`Close`}>
                            <ActionIcon
                                variant="light"
                                onClick={onClose}
                            >
                                <IconX size={16} />
                            </ActionIcon>
                        </Tooltip>
                    </Group>
                </Group>
            }
        >
            <Stack gap={0}>
                <Divider />
                <KronixNotificationPanel
                    maxHeight={isMobile ? window.innerHeight - 120 : 600}
                    showHeader={false}
                    compact={isMobile}
                    autoRefresh={true}
                />
            </Stack>
        </Drawer>
    );
}