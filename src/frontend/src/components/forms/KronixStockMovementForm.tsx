import { t } from '@lingui/core/macro';
import {
    Stack,
    Card,
    Group,
    Button,
    Text,
    Alert,
    SegmentedControl,
    NumberInput,
    TextInput,
    Textarea,
    Select,
    ActionIcon,
    Badge,
    Paper,
    Loader,
    Center,
    Tooltip,
    Kbd,
    Box,
    Transition,
    Affix,
    Progress
} from '@mantine/core';
import {
    IconTrendingUp,
    IconTrendingDown,
    IconPackage,
    IconCheck,
    IconX,
    IconScan,
    IconSearch,
    IconAlertCircle,
    IconPlus,
    IconMinus,
    IconKeyboard,
    IconDeviceMobile,
    IconSwipe,
    IconTouchId
} from '@tabler/icons-react';
import { useForm } from '@mantine/form';
import { useMediaQuery, useHotkeys, useViewportSize, useDisclosure } from '@mantine/hooks';
import { notifications } from '@mantine/notifications';
import { useState, useEffect, useMemo, useRef, useCallback } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';

import { useApi } from '../../contexts/ApiContext';
import { Thumbnail } from '../images/Thumbnail';
import { MobileOptimizedNumberInput } from '../mobile/MobileOptimizedInput';
import { TouchOptimizedCard } from '../mobile/TouchOptimizedCard';
import { MobileValidationFeedback } from '../mobile/MobileValidationFeedback';

interface KronixStockMovementFormProps {
    initialPartId?: number;
    movementType?: 'Inward' | 'Outward';
    onSuccess?: () => void;
    compact?: boolean;
}

interface PartOption {
    value: string;
    label: string;
    part: any;
}

/**
 * Mobile-optimized stock movement form for inward/outward transactions
 * Features touch-friendly controls, streamlined workflow, and responsive design
 */
export function KronixStockMovementForm({
    initialPartId,
    movementType = 'Inward',
    onSuccess,
    compact = false
}: KronixStockMovementFormProps) {
    const api = useApi();
    const queryClient = useQueryClient();
    const isMobile = useMediaQuery('(max-width: 768px)');
    const isTablet = useMediaQuery('(min-width: 769px) and (max-width: 1024px)');
    const { height: viewportHeight } = useViewportSize();

    // Mobile-specific state
    const [showMobileHelp, { toggle: toggleMobileHelp }] = useDisclosure(false);
    const [formProgress, setFormProgress] = useState(0);

    // Refs for focus management
    const quantityInputRef = useRef<HTMLInputElement>(null);
    const searchInputRef = useRef<HTMLInputElement>(null);
    const formRef = useRef<HTMLFormElement>(null);

    // Form state
    const [selectedMovementType, setSelectedMovementType] = useState<'Inward' | 'Outward'>(movementType);
    const [selectedPart, setSelectedPart] = useState<any>(null);
    const [partSearchQuery, setPartSearchQuery] = useState('');
    const [showPartSearch, setShowPartSearch] = useState(!initialPartId);
    const [isSubmitting, setIsSubmitting] = useState(false);

    // Mobile haptic feedback simulation
    const triggerHapticFeedback = useCallback((type: 'light' | 'medium' | 'heavy' = 'light') => {
        if (isMobile && 'vibrate' in navigator) {
            const patterns = {
                light: [10],
                medium: [20],
                heavy: [30]
            };
            navigator.vibrate(patterns[type]);
        }
    }, [isMobile]);

    // Form validation and submission
    const form = useForm({
        initialValues: {
            part: initialPartId?.toString() || '',
            quantity: 1,
            reason_project: '',
            notes: ''
        },
        validate: {
            part: (value) => (!value ? t`Please select a part` : null),
            quantity: (value) => {
                if (!value || value <= 0) return t`Quantity must be greater than 0`;
                if (selectedMovementType === 'Outward' && selectedPart && value > selectedPart.in_stock) {
                    return t`Cannot remove more than available stock (${selectedPart.in_stock})`;
                }
                return null;
            }
        }
    });

    // Fetch parts for selection
    const partsQuery = useQuery({
        queryKey: ['parts-search', partSearchQuery],
        queryFn: () => api.get('/api/part/', {
            params: {
                search: partSearchQuery,
                active: true,
                limit: 20,
                ordering: 'name'
            }
        }).then(res => res.data.results || []),
        enabled: showPartSearch && partSearchQuery.length >= 2
    });

    // Fetch specific part details when initialPartId is provided
    const initialPartQuery = useQuery({
        queryKey: ['part-detail', initialPartId],
        queryFn: () => api.get(`/api/part/${initialPartId}/`).then(res => res.data),
        enabled: !!initialPartId && !selectedPart
    });

    // Set initial part when data is loaded
    useEffect(() => {
        if (initialPartQuery.data && !selectedPart) {
            setSelectedPart(initialPartQuery.data);
            form.setFieldValue('part', initialPartQuery.data.pk.toString());
            setShowPartSearch(false);
        }
    }, [initialPartQuery.data, selectedPart]);

    // Calculate form progress for mobile users
    useEffect(() => {
        if (!isMobile) return;

        let progress = 0;
        const steps = 4; // part, quantity, reason (optional), notes (optional)

        if (selectedPart) progress += 25;
        if (form.values.quantity > 0) progress += 25;
        if (form.values.reason_project) progress += 25;
        if (form.values.notes) progress += 25;

        setFormProgress(progress);
    }, [selectedPart, form.values, isMobile]);

    // Keyboard shortcuts for desktop users
    useHotkeys([
        ['ctrl+Enter', () => {
            if (selectedPart && !stockMovementMutation.isPending) {
                handleSubmit();
            }
        }],
        ['ctrl+i', () => {
            if (!initialPartId) {
                setSelectedMovementType('Inward');
            }
        }],
        ['ctrl+o', () => {
            if (!initialPartId) {
                setSelectedMovementType('Outward');
            }
        }],
        ['ctrl+f', () => {
            if (showPartSearch && searchInputRef.current) {
                searchInputRef.current.focus();
            }
        }],
        ['ctrl+q', () => {
            if (selectedPart && quantityInputRef.current) {
                quantityInputRef.current.focus();
            }
        }]
    ]);

    // Stock movement mutation
    const stockMovementMutation = useMutation({
        mutationFn: async (data: any) => {
            setIsSubmitting(true);
            return api.post('/api/stock/transaction/', {
                part: selectedPart.pk,
                movement_type: selectedMovementType,
                quantity_changed: data.quantity,
                reason_project: data.reason_project,
                notes: data.notes
            });
        },
        onSuccess: () => {
            setIsSubmitting(false);
            notifications.show({
                title: t`Success`,
                message: t`Stock ${selectedMovementType.toLowerCase()} recorded successfully`,
                color: 'green',
                icon: <IconCheck size={16} />,
                autoClose: 3000
            });

            // Reset form
            form.reset();
            setSelectedPart(null);
            if (!initialPartId) {
                setShowPartSearch(true);
                // Focus search input for next entry
                setTimeout(() => {
                    if (searchInputRef.current) {
                        searchInputRef.current.focus();
                    }
                }, 100);
            }

            // Invalidate related queries
            queryClient.invalidateQueries({ queryKey: ['stock-movement-stats'] });
            queryClient.invalidateQueries({ queryKey: ['recent-stock-transactions'] });
            queryClient.invalidateQueries({ queryKey: ['dashboard-metrics'] });

            onSuccess?.();
        },
        onError: (error: any) => {
            setIsSubmitting(false);
            notifications.show({
                title: t`Error`,
                message: error.response?.data?.message || t`Failed to record stock movement`,
                color: 'red',
                icon: <IconX size={16} />,
                autoClose: 5000
            });
        }
    });

    // Convert parts to select options
    const partOptions: PartOption[] = useMemo(() => {
        if (!partsQuery.data) return [];

        return partsQuery.data.map((part: any) => ({
            value: part.pk.toString(),
            label: `${part.name} (${part.IPN || 'No IPN'}) - Stock: ${part.in_stock || 0}`,
            part: part
        }));
    }, [partsQuery.data]);

    const handlePartSelect = (value: string | null) => {
        if (!value) {
            setSelectedPart(null);
            form.setFieldValue('part', '');
            return;
        }

        const option = partOptions.find(opt => opt.value === value);
        if (option) {
            setSelectedPart(option.part);
            form.setFieldValue('part', value);
            setShowPartSearch(false);
        }
    };

    const handleSubmit = form.onSubmit((values) => {
        if (!selectedPart) {
            notifications.show({
                title: t`Error`,
                message: t`Please select a part`,
                color: 'red'
            });
            return;
        }

        stockMovementMutation.mutate(values);
    });

    const maxQuantity = selectedMovementType === 'Outward' && selectedPart
        ? selectedPart.in_stock
        : undefined;

    return (
        <>
            {/* Mobile Progress Indicator */}
            {isMobile && formProgress > 0 && (
                <Affix position={{ top: 0, left: 0, right: 0 }} zIndex={100}>
                    <Progress
                        value={formProgress}
                        size="xs"
                        color={selectedMovementType === 'Inward' ? 'green' : 'red'}
                        style={{
                            borderRadius: 0,
                            backgroundColor: 'rgba(255, 255, 255, 0.9)',
                            backdropFilter: 'blur(10px)'
                        }}
                    />
                </Affix>
            )}

            <TouchOptimizedCard
                withBorder
                shadow="sm"
                p={compact ? 'sm' : 'md'}
                enableTouchFeedback={false}
            >
                <form ref={formRef} onSubmit={handleSubmit}>
                    <Stack gap={isMobile ? 'sm' : 'md'}>
                        {/* Header with movement type selector */}
                        <Group justify="space-between" align="flex-start" wrap="nowrap">
                            <Group gap="xs">
                                {selectedMovementType === 'Inward' ? (
                                    <IconTrendingUp size={24} color="green" />
                                ) : (
                                    <IconTrendingDown size={24} color="red" />
                                )}
                                <Text size={isMobile ? 'lg' : 'xl'} fw={600}>
                                    {t`Stock Movement`}
                                </Text>
                                {isMobile && (
                                    <Tooltip label={t`Mobile optimized interface`}>
                                        <IconDeviceMobile size={16} color="blue" />
                                    </Tooltip>
                                )}
                            </Group>

                            {!initialPartId && (
                                <SegmentedControl
                                    size={isMobile ? 'sm' : 'md'}
                                    value={selectedMovementType}
                                    onChange={(value) => {
                                        setSelectedMovementType(value as 'Inward' | 'Outward');
                                        triggerHapticFeedback('light');
                                    }}
                                    data={[
                                        {
                                            label: (
                                                <Group gap="xs" justify="center">
                                                    <IconTrendingUp size={16} />
                                                    <Text size="sm">{t`Inward`}</Text>
                                                </Group>
                                            ),
                                            value: 'Inward'
                                        },
                                        {
                                            label: (
                                                <Group gap="xs" justify="center">
                                                    <IconTrendingDown size={16} />
                                                    <Text size="sm">{t`Outward`}</Text>
                                                </Group>
                                            ),
                                            value: 'Outward'
                                        }
                                    ]}
                                />
                            )}
                        </Group>

                        {/* Part Selection */}
                        {showPartSearch ? (
                            <Stack gap="xs">
                                <Text size="sm" fw={500}>{t`Select Part`}</Text>
                                <Group gap="xs">
                                    <TextInput
                                        ref={searchInputRef}
                                        flex={1}
                                        placeholder={t`Search parts by name or IPN...`}
                                        value={partSearchQuery}
                                        onChange={(e) => setPartSearchQuery(e.target.value)}
                                        leftSection={<IconSearch size={16} />}
                                        size={isMobile ? 'md' : 'sm'}
                                        rightSection={!isMobile && (
                                            <Tooltip label={t`Ctrl+F to focus`} position="top">
                                                <Box>
                                                    <Kbd size="xs">Ctrl+F</Kbd>
                                                </Box>
                                            </Tooltip>
                                        )}
                                    />
                                    {isMobile && (
                                        <Tooltip label={t`Scan barcode (coming soon)`}>
                                            <ActionIcon
                                                size="lg"
                                                variant="light"
                                                color="blue"
                                                onClick={() => {
                                                    notifications.show({
                                                        title: t`Coming Soon`,
                                                        message: t`Barcode scanning will be available in a future update`,
                                                        color: 'blue'
                                                    });
                                                }}
                                            >
                                                <IconScan size={18} />
                                            </ActionIcon>
                                        </Tooltip>
                                    )}
                                </Group>

                                {partsQuery.isLoading && partSearchQuery.length >= 2 && (
                                    <Center p="md">
                                        <Loader size="sm" />
                                    </Center>
                                )}

                                {partOptions.length > 0 && (
                                    <Select
                                        data={partOptions}
                                        placeholder={t`Choose from search results...`}
                                        searchable
                                        clearable
                                        size={isMobile ? 'md' : 'sm'}
                                        onChange={handlePartSelect}
                                        maxDropdownHeight={200}
                                    />
                                )}
                            </Stack>
                        ) : selectedPart && (
                            <Paper withBorder p="sm" bg="gray.0">
                                <Group gap="sm" wrap="nowrap">
                                    <Thumbnail
                                        src={selectedPart.thumbnail}
                                        size={isMobile ? 50 : 40}
                                    />
                                    <Stack gap={2} flex={1}>
                                        <Text size="sm" fw={500} lineClamp={1}>
                                            {selectedPart.name}
                                        </Text>
                                        <Group gap="xs">
                                            <Text size="xs" c="dimmed">
                                                {selectedPart.IPN || t`No IPN`}
                                            </Text>
                                            <Badge
                                                size="xs"
                                                variant="light"
                                                color={selectedPart.in_stock > 0 ? 'green' : 'red'}
                                            >
                                                {t`Stock: ${selectedPart.in_stock || 0}`}
                                            </Badge>
                                        </Group>
                                    </Stack>
                                    {!initialPartId && (
                                        <ActionIcon
                                            size="sm"
                                            variant="subtle"
                                            onClick={() => {
                                                setSelectedPart(null);
                                                setShowPartSearch(true);
                                                form.setFieldValue('part', '');
                                            }}
                                        >
                                            <IconX size={16} />
                                        </ActionIcon>
                                    )}
                                </Group>
                            </Paper>
                        )}

                        {/* Quantity Input */}
                        {selectedPart && (
                            <Stack gap="xs">
                                {isMobile ? (
                                    <MobileOptimizedNumberInput
                                        ref={quantityInputRef}
                                        label={t`Quantity`}
                                        placeholder={t`Enter quantity...`}
                                        min={1}
                                        max={maxQuantity}
                                        size="md"
                                        {...form.getInputProps('quantity')}
                                        leftSection={<IconPackage size={16} />}
                                        showQuickButtons={true}
                                        onQuickIncrement={() => {
                                            const currentValue = form.values.quantity;
                                            const newValue = currentValue + 1;
                                            if (!maxQuantity || newValue <= maxQuantity) {
                                                form.setFieldValue('quantity', newValue);
                                                triggerHapticFeedback('light');
                                            }
                                        }}
                                        onQuickDecrement={() => {
                                            const currentValue = form.values.quantity;
                                            if (currentValue > 1) {
                                                form.setFieldValue('quantity', currentValue - 1);
                                                triggerHapticFeedback('light');
                                            }
                                        }}
                                        quickButtonsDisabled={{
                                            increment: maxQuantity ? form.values.quantity >= maxQuantity : false,
                                            decrement: form.values.quantity <= 1
                                        }}
                                    />
                                ) : (
                                    <NumberInput
                                        ref={quantityInputRef}
                                        label={t`Quantity`}
                                        placeholder={t`Enter quantity...`}
                                        min={1}
                                        max={maxQuantity}
                                        size="sm"
                                        {...form.getInputProps('quantity')}
                                        leftSection={<IconPackage size={16} />}
                                        rightSection={
                                            maxQuantity && (
                                                <Text size="xs" c="dimmed" pr="sm">
                                                    {t`Max: ${maxQuantity}`}
                                                </Text>
                                            )
                                        }
                                        description={t`Ctrl+Q to focus`}
                                    />
                                )}

                                {/* Mobile-specific max quantity indicator */}
                                {isMobile && maxQuantity && (
                                    <Text size="xs" c="dimmed" ta="center">
                                        {t`Maximum available: ${maxQuantity}`}
                                    </Text>
                                )}

                                {/* Enhanced mobile validation feedback */}
                                {form.errors.quantity && (
                                    <MobileValidationFeedback
                                        type="error"
                                        message={form.errors.quantity}
                                        compact={isMobile}
                                    />
                                )}

                                {selectedMovementType === 'Outward' && selectedPart.in_stock === 0 && (
                                    <MobileValidationFeedback
                                        type="warning"
                                        message={t`This part is out of stock`}
                                        compact={isMobile}
                                    />
                                )}
                            </Stack>
                        )}

                        {/* Reason/Project Field */}
                        {selectedPart && (
                            <TextInput
                                label={t`Reason/Project`}
                                placeholder={t`Optional: Enter reason or project name...`}
                                size={isMobile ? 'md' : 'sm'}
                                {...form.getInputProps('reason_project')}
                            />
                        )}

                        {/* Notes Field */}
                        {selectedPart && (
                            <Textarea
                                label={t`Notes`}
                                placeholder={t`Optional: Additional notes...`}
                                size={isMobile ? 'md' : 'sm'}
                                minRows={isMobile ? 2 : 3}
                                maxRows={isMobile ? 4 : 6}
                                {...form.getInputProps('notes')}
                            />
                        )}

                        {/* Submit Button */}
                        {selectedPart && (
                            <Stack gap="xs">
                                <Button
                                    type="submit"
                                    size={isMobile ? 'md' : 'sm'}
                                    loading={stockMovementMutation.isPending || isSubmitting}
                                    color={selectedMovementType === 'Inward' ? 'green' : 'red'}
                                    leftSection={
                                        selectedMovementType === 'Inward' ? (
                                            <IconTrendingUp size={16} />
                                        ) : (
                                            <IconTrendingDown size={16} />
                                        )
                                    }
                                    fullWidth={isMobile}
                                    disabled={!selectedPart || form.values.quantity <= 0}
                                >
                                    {t`Record ${selectedMovementType} Movement`}
                                </Button>

                                {/* Desktop keyboard shortcuts hint */}
                                {!isMobile && (
                                    <Group justify="center" gap="md">
                                        <Group gap="xs">
                                            <Kbd size="xs">Ctrl+Enter</Kbd>
                                            <Text size="xs" c="dimmed">{t`Submit`}</Text>
                                        </Group>
                                        <Group gap="xs">
                                            <Kbd size="xs">Ctrl+I</Kbd>
                                            <Text size="xs" c="dimmed">{t`Inward`}</Text>
                                        </Group>
                                        <Group gap="xs">
                                            <Kbd size="xs">Ctrl+O</Kbd>
                                            <Text size="xs" c="dimmed">{t`Outward`}</Text>
                                        </Group>
                                    </Group>
                                )}
                            </Stack>
                        )}
                    </Stack>
                </form>
            </TouchOptimizedCard>
        </>
    );
}