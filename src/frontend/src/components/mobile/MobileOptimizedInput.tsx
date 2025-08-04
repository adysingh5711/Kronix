import { forwardRef } from 'react';
import { NumberInput, NumberInputProps, Group, ActionIcon, Tooltip } from '@mantine/core';
import { IconPlus, IconMinus } from '@tabler/icons-react';
import { useMediaQuery } from '@mantine/hooks';

interface MobileOptimizedNumberInputProps extends NumberInputProps {
    showQuickButtons?: boolean;
    onQuickIncrement?: () => void;
    onQuickDecrement?: () => void;
    quickButtonsDisabled?: {
        increment?: boolean;
        decrement?: boolean;
    };
}

/**
 * Mobile-optimized number input with touch-friendly quick increment/decrement buttons
 */
export const MobileOptimizedNumberInput = forwardRef<HTMLInputElement, MobileOptimizedNumberInputProps>(
    ({
        showQuickButtons = true,
        onQuickIncrement,
        onQuickDecrement,
        quickButtonsDisabled,
        ...props
    }, ref) => {
        const isMobile = useMediaQuery('(max-width: 768px)');

        if (!isMobile || !showQuickButtons) {
            return <NumberInput ref={ref} {...props} />;
        }

        return (
            <Group gap="xs" align="flex-end">
                <NumberInput
                    ref={ref}
                    {...props}
                    flex={1}
                />

                <Group gap="xs">
                    <Tooltip label="Decrease quantity">
                        <ActionIcon
                            size="lg"
                            variant="light"
                            color="red"
                            onClick={onQuickDecrement}
                            disabled={quickButtonsDisabled?.decrement}
                        >
                            <IconMinus size={18} />
                        </ActionIcon>
                    </Tooltip>
                    <Tooltip label="Increase quantity">
                        <ActionIcon
                            size="lg"
                            variant="light"
                            color="green"
                            onClick={onQuickIncrement}
                            disabled={quickButtonsDisabled?.increment}
                        >
                            <IconPlus size={18} />
                        </ActionIcon>
                    </Tooltip>
                </Group>
            </Group>
        );
    }
);

MobileOptimizedNumberInput.displayName = 'MobileOptimizedNumberInput';