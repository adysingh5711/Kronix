import { t } from '@lingui/core/macro';
import { Modal, Stack } from '@mantine/core';
import { useMediaQuery } from '@mantine/hooks';

import { KronixStockMovementForm } from '../forms/KronixStockMovementForm';

interface KronixStockMovementModalProps {
    opened: boolean;
    onClose: () => void;
    partId?: number;
    movementType?: 'Inward' | 'Outward';
    title?: string;
}

/**
 * Modal wrapper for the stock movement form
 */
export function KronixStockMovementModal({
    opened,
    onClose,
    partId,
    movementType = 'Inward',
    title
}: KronixStockMovementModalProps) {
    const isMobile = useMediaQuery('(max-width: 768px)');

    const modalTitle = title || (movementType === 'Inward' ? t`Stock Inward` : t`Stock Outward`);

    return (
        <Modal
            opened={opened}
            onClose={onClose}
            title={modalTitle}
            size={isMobile ? '100%' : 'lg'}
            fullScreen={isMobile}
            centered={!isMobile}
            styles={{
                body: {
                    padding: isMobile ? 'xs' : 'md',
                },
                header: {
                    padding: isMobile ? 'sm' : 'md',
                },
            }}
        >
            <KronixStockMovementForm
                initialPartId={partId}
                movementType={movementType}
                onSuccess={() => onClose()}
                onCancel={onClose}
                compact={isMobile}
            />
        </Modal>
    );
}