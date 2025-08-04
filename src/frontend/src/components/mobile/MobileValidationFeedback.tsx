import { ReactNode } from 'react';
import { Alert, Text, Group, ActionIcon } from '@mantine/core';
import { IconAlertCircle, IconCheck, IconX } from '@tabler/icons-react';
import { useMediaQuery } from '@mantine/hooks';

interface MobileValidationFeedbackProps {
    type: 'error' | 'success' | 'warning' | 'info';
    message: string;
    onDismiss?: () => void;
    compact?: boolean;
    children?: ReactNode;
}

/**
 * Mobile-optimized validation feedback component with touch-friendly dismiss
 */
export function MobileValidationFeedback({
    type,
    message,
    onDismiss,
    compact = false,
    children
}: MobileValidationFeedbackProps) {
    const isMobile = useMediaQuery('(max-width: 768px)');

    const getIcon = () => {
        switch (type) {
            case 'error':
                return <IconX size={16} />;
            case 'success':
                return <IconCheck size={16} />;
            case 'warning':
            case 'info':
            default:
                return <IconAlertCircle size={16} />;
        }
    };

    const getColor = () => {
        switch (type) {
            case 'error':
                return 'red';
            case 'success':
                return 'green';
            case 'warning':
                return 'orange';
            case 'info':
            default:
                return 'blue';
        }
    };

    if (isMobile && compact) {
        return (
            <Group
                gap="xs"
                p="xs"
                style={{
                    backgroundColor: `var(--mantine-color-${getColor()}-0)`,
                    borderRadius: 'var(--mantine-radius-sm)',
                    border: `1px solid var(--mantine-color-${getColor()}-3)`
                }}
            >
                {getIcon()}
                <Text size="sm" flex={1} c={getColor()}>
                    {message}
                </Text>
                {onDismiss && (
                    <ActionIcon
                        size="sm"
                        variant="subtle"
                        color={getColor()}
                        onClick={onDismiss}
                    >
                        <IconX size={12} />
                    </ActionIcon>
                )}
            </Group>
        );
    }

    return (
        <Alert
            icon={getIcon()}
            color={getColor()}
            size={isMobile ? 'md' : 'sm'}
            withCloseButton={!!onDismiss}
            onClose={onDismiss}
        >
            {message}
            {children}
        </Alert>
    );
}