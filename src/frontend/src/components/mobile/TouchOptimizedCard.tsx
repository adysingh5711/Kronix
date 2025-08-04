import { ReactNode } from 'react';
import { Card, CardProps } from '@mantine/core';
import { useMediaQuery } from '@mantine/hooks';

interface TouchOptimizedCardProps extends CardProps {
    children: ReactNode;
    onTap?: () => void;
    enableTouchFeedback?: boolean;
}

/**
 * Card component optimized for touch interactions with proper feedback
 */
export function TouchOptimizedCard({
    children,
    onTap,
    enableTouchFeedback = true,
    ...props
}: TouchOptimizedCardProps) {
    const isMobile = useMediaQuery('(max-width: 768px)');

    const touchStyles = isMobile && enableTouchFeedback ? {
        cursor: onTap ? 'pointer' : 'default',
        transition: 'all 0.2s ease',
        ':hover': {
            transform: 'translateY(-1px)',
            boxShadow: '0 4px 12px rgba(0, 0, 0, 0.1)'
        },
        ':active': {
            transform: 'translateY(0px)',
            boxShadow: '0 2px 6px rgba(0, 0, 0, 0.1)'
        }
    } : {};

    return (
        <Card
            {...props}
            onClick={onTap}
            style={{
                ...touchStyles,
                ...props.style
            }}
        >
            {children}
        </Card>
    );
}