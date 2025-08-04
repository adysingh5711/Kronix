import { t } from '@lingui/core/macro';
import {
    Button,
    Group,
    ActionIcon,
    Tooltip,
    Menu,
    Divider
} from '@mantine/core';
import {
    IconArrowUp,
    IconArrowDown,
    IconPackage,
    IconPlus,
    IconMinus,
    IconDots
} from '@tabler/icons-react';
import { useState } from 'react';
import { useMediaQuery } from '@mantine/hooks';

import { KronixStockMovementModal } from '../modals/KronixStockMovementModal';

interface KronixStockMovementButtonsProps {
    partId?: number;
    variant?: 'buttons' | 'menu' | 'compact';
    size?: 'xs' | 'sm' | 'md' | 'lg';
    showLabels?: boolean;
}

/**
 * Quick action buttons for stock movements
 */
export function KronixStockMovementButtons({
    partId,
    variant = 'buttons',
    size = 'sm',
    showLabels = true
}: KronixStockMovementButtonsProps) {
    const [modalOpened, setModalOpened] = useState(false);
    const [movementType, setMovementType] = useState<'Inward' | 'Outward'>('Inward');
    const isMobile = useMediaQuery('(max-width: 768px)');

    const handleOpenModal = (type: 'Inward' | 'Outward') => {
        setMovementType(type);
        setModalOpened(true);
    };

    // Compact variant for mobile or tight spaces
    if (variant === 'compact') {
        return (
            <>
                <Group gap="xs">
                    <Tooltip label={t`Stock Inward`}>
                        <ActionIcon
                            variant="light"
                            color="green"
                            size={size}
                            onClick={() => handleOpenModal('Inward')}
                        >
                            <IconArrowUp size={16} />
                        </ActionIcon>
                    </Tooltip>

                    <Tooltip label={t`Stock Outward`}>
                        <ActionIcon
                            variant="light"
                            color="red"
                            size={size}
                            onClick={() => handleOpenModal('Outward')}
                        >
                            <IconArrowDown size={16} />
                        </ActionIcon>
                    </Tooltip>
                </Group>

                <KronixStockMovementModal
                    opened={modalOpened}
                    onClose={() => setModalOpened(false)}
                    partId={partId}
                    movementType={movementType}
                />
            </>
        );
    }

    // Menu variant for dropdown menus
    if (variant === 'menu') {
        return (
            <>
                <Menu position="bottom-end" withinPortal>
                    <Menu.Target>
                        <ActionIcon variant="light" size={size}>
                            <IconPackage size={16} />
                        </ActionIcon>
                    </Menu.Target>
                    <Menu.Dropdown>
                        <Menu.Label>{t`Stock Movements`}</Menu.Label>
                        <Menu.Item
                            leftSection={<IconArrowUp size={16} />}
                            color="green"
                            onClick={() => handleOpenModal('Inward')}
                        >
                            {t`Stock Inward`}
                        </Menu.Item>
                        <Menu.Item
                            leftSection={<IconArrowDown size={16} />}
                            color="red"
                            onClick={() => handleOpenModal('Outward')}
                        >
                            {t`Stock Outward`}
                        </Menu.Item>
                    </Menu.Dropdown>
                </Menu>

                <KronixStockMovementModal
                    opened={modalOpened}
                    onClose={() => setModalOpened(false)}
                    partId={partId}
                    movementType={movementType}
                />
            </>
        );
    }

    // Default buttons variant
    return (
        <>
            <Group gap="xs" grow={isMobile}>
                <Button
                    variant="light"
                    color="green"
                    leftSection={<IconArrowUp size={16} />}
                    onClick={() => handleOpenModal('Inward')}
                    size={size}
                    fullWidth={isMobile}
                >
                    {showLabels ? t`Stock In` : ''}
                </Button>

                <Button
                    variant="light"
                    color="red"
                    leftSection={<IconArrowDown size={16} />}
                    onClick={() => handleOpenModal('Outward')}
                    size={size}
                    fullWidth={isMobile}
                >
                    {showLabels ? t`Stock Out` : ''}
                </Button>
            </Group>

            <KronixStockMovementModal
                opened={modalOpened}
                onClose={() => setModalOpened(false)}
                partId={partId}
                movementType={movementType}
            />
        </>
    );
}

/**
 * Floating action button for quick stock movements (mobile-optimized)
 */
export function KronixStockMovementFAB() {
    const [modalOpened, setModalOpened] = useState(false);
    const [movementType, setMovementType] = useState<'Inward' | 'Outward'>('Inward');

    return (
        <>
            <Menu position="top-end" withinPortal>
                <Menu.Target>
                    <ActionIcon
                        variant="filled"
                        color="blue"
                        size="xl"
                        radius="xl"
                        style={{
                            position: 'fixed',
                            bottom: '20px',
                            right: '20px',
                            zIndex: 1000,
                            boxShadow: '0 4px 12px rgba(0, 0, 0, 0.15)',
                        }}
                    >
                        <IconPackage size={24} />
                    </ActionIcon>
                </Menu.Target>
                <Menu.Dropdown>
                    <Menu.Label>{t`Quick Stock Movement`}</Menu.Label>
                    <Menu.Item
                        leftSection={<IconPlus size={16} />}
                        color="green"
                        onClick={() => {
                            setMovementType('Inward');
                            setModalOpened(true);
                        }}
                    >
                        {t`Add Stock (Inward)`}
                    </Menu.Item>
                    <Menu.Item
                        leftSection={<IconMinus size={16} />}
                        color="red"
                        onClick={() => {
                            setMovementType('Outward');
                            setModalOpened(true);
                        }}
                    >
                        {t`Remove Stock (Outward)`}
                    </Menu.Item>
                </Menu.Dropdown>
            </Menu>

            <KronixStockMovementModal
                opened={modalOpened}
                onClose={() => setModalOpened(false)}
                movementType={movementType}
            />
        </>
    );
}