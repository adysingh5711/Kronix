import { t } from '@lingui/core/macro';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MantineProvider } from '@mantine/core';
import { BrowserRouter } from 'react-router-dom';

import { KronixNotificationPanel, KronixNotificationBadge } from './KronixNotificationPanel';
import { KronixNotificationDrawer } from './KronixNotificationDrawer';
import { ApiContext } from '../../contexts/ApiContext';

// Mock API context
const mockApi = {
    get: jest.fn(),
    post: jest.fn(),
    patch: jest.fn(),
    delete: jest.fn(),
};

const mockNotifications = {
    count: 3,
    results: [
        {
            id: 1,
            alert_type: 'low_stock',
            alert_type_display: 'Low Stock Alert',
            severity: 'high',
            severity_display: 'High',
            message: 'Stock for Test Resistor is below critical threshold',
            created_date: '2024-01-15T10:30:00Z',
            is_read: false,
            part_detail: {
                id: 1,
                name: 'Test Resistor',
                description: '10K Ohm resistor',
                IPN: 'R001',
                datasheet_link: 'https://example.com/datasheet.pdf'
            },
            age_in_days: 2,
            is_critical: true,
            is_part_related: true
        },
        {
            id: 2,
            alert_type: 'old_stock',
            alert_type_display: 'Old Stock Alert',
            severity: 'medium',
            severity_display: 'Medium',
            message: 'Component Test Capacitor has not moved in 120 days',
            created_date: '2024-01-14T15:45:00Z',
            is_read: false,
            part_detail: {
                id: 2,
                name: 'Test Capacitor',
                description: '100uF capacitor',
                IPN: 'C001'
            },
            age_in_days: 3,
            is_critical: false,
            is_part_related: true
        },
        {
            id: 3,
            alert_type: 'system',
            alert_type_display: 'System Alert',
            severity: 'low',
            severity_display: 'Low',
            message: 'System maintenance scheduled for tonight',
            created_date: '2024-01-13T09:00:00Z',
            is_read: true,
            age_in_days: 4,
            is_critical: false,
            is_part_related: false
        }
    ]
};

const mockUnreadCount = {
    unread_count: 2,
    timestamp: '2024-01-15T12:00:00Z'
};

/**
 * Test wrapper component
 */
function TestWrapper({ children }: { children: React.ReactNode }) {
    const queryClient = new QueryClient({
        defaultOptions: {
            queries: {
                retry: false,
            },
        },
    });

    return (
        <QueryClientProvider client={queryClient}>
            <MantineProvider>
                <BrowserRouter>
                    <ApiContext.Provider value={mockApi}>
                        {children}
                    </ApiContext.Provider>
                </BrowserRouter>
            </MantineProvider>
        </QueryClientProvider>
    );
}

describe('KronixNotificationPanel', () => {
    beforeEach(() => {
        mockApi.get.mockImplementation((url) => {
            if (url.includes('unread-count')) {
                return Promise.resolve({ data: mockUnreadCount });
            }
            return Promise.resolve({ data: mockNotifications });
        });
        mockApi.post.mockResolvedValue({ data: { success: true } });
    });

    afterEach(() => {
        jest.clearAllMocks();
    });

    test('renders notification panel with header', async () => {
        render(
            <TestWrapper>
                <KronixNotificationPanel />
            </TestWrapper>
        );

        expect(screen.getByText('Notifications')).toBeInTheDocument();

        await waitFor(() => {
            expect(screen.getByText('Unread')).toBeInTheDocument();
            expect(screen.getByText('All')).toBeInTheDocument();
            expect(screen.getByText('Critical')).toBeInTheDocument();
        });
    });

    test('displays notifications correctly', async () => {
        render(
            <TestWrapper>
                <KronixNotificationPanel />
            </TestWrapper>
        );

        await waitFor(() => {
            expect(screen.getByText('Stock for Test Resistor is below critical threshold')).toBeInTheDocument();
            expect(screen.getByText('Component Test Capacitor has not moved in 120 days')).toBeInTheDocument();
            expect(screen.getByText('Low Stock Alert')).toBeInTheDocument();
            expect(screen.getByText('Old Stock Alert')).toBeInTheDocument();
        });
    });

    test('filters notifications correctly', async () => {
        render(
            <TestWrapper>
                <KronixNotificationPanel />
            </TestWrapper>
        );

        await waitFor(() => {
            expect(screen.getByText('Unread')).toBeInTheDocument();
        });

        // Click on "All" filter
        fireEvent.click(screen.getByText('All'));

        await waitFor(() => {
            expect(mockApi.get).toHaveBeenCalledWith(
                '/api/notifications/notifications/',
                expect.objectContaining({
                    params: expect.objectContaining({
                        ordering: '-created_date',
                        limit: 50
                    })
                })
            );
        });
    });

    test('marks notification as read', async () => {
        render(
            <TestWrapper>
                <KronixNotificationPanel />
            </TestWrapper>
        );

        await waitFor(() => {
            expect(screen.getByText('Stock for Test Resistor is below critical threshold')).toBeInTheDocument();
        });

        // Find and click the mark as read button
        const markReadButtons = screen.getAllByLabelText('Mark as read');
        fireEvent.click(markReadButtons[0]);

        await waitFor(() => {
            expect(mockApi.post).toHaveBeenCalledWith(
                '/api/notifications/notifications/mark-read/',
                { notification_ids: [1] }
            );
        });
    });

    test('dismisses notification', async () => {
        render(
            <TestWrapper>
                <KronixNotificationPanel />
            </TestWrapper>
        );

        await waitFor(() => {
            expect(screen.getByText('Stock for Test Resistor is below critical threshold')).toBeInTheDocument();
        });

        // Find and click the menu button
        const menuButtons = screen.getAllByRole('button');
        const menuButton = menuButtons.find(btn => btn.getAttribute('aria-label')?.includes('menu'));
        if (menuButton) {
            fireEvent.click(menuButton);
        }

        await waitFor(() => {
            const dismissButton = screen.getByText('Dismiss');
            fireEvent.click(dismissButton);
        });

        await waitFor(() => {
            expect(mockApi.post).toHaveBeenCalledWith(
                '/api/notifications/notifications/1/dismiss/'
            );
        });
    });

    test('marks all notifications as read', async () => {
        render(
            <TestWrapper>
                <KronixNotificationPanel />
            </TestWrapper>
        );

        await waitFor(() => {
            expect(screen.getByLabelText('Mark all as read')).toBeInTheDocument();
        });

        fireEvent.click(screen.getByLabelText('Mark all as read'));

        await waitFor(() => {
            expect(mockApi.post).toHaveBeenCalledWith(
                '/api/notifications/notifications/mark-all-read/'
            );
        });
    });

    test('refreshes notifications', async () => {
        render(
            <TestWrapper>
                <KronixNotificationPanel />
            </TestWrapper>
        );

        await waitFor(() => {
            expect(screen.getByLabelText('Refresh')).toBeInTheDocument();
        });

        fireEvent.click(screen.getByLabelText('Refresh'));

        await waitFor(() => {
            expect(mockApi.get).toHaveBeenCalledTimes(3); // Initial load + refresh
        });
    });

    test('renders in compact mode', async () => {
        render(
            <TestWrapper>
                <KronixNotificationPanel compact={true} />
            </TestWrapper>
        );

        await waitFor(() => {
            expect(screen.getByText('Notifications')).toBeInTheDocument();
        });

        // In compact mode, text should be smaller
        const notificationText = screen.getByText('Stock for Test Resistor is below critical threshold');
        expect(notificationText).toBeInTheDocument();
    });

    test('handles empty state', async () => {
        mockApi.get.mockImplementation((url) => {
            if (url.includes('unread-count')) {
                return Promise.resolve({ data: { unread_count: 0 } });
            }
            return Promise.resolve({ data: { count: 0, results: [] } });
        });

        render(
            <TestWrapper>
                <KronixNotificationPanel />
            </TestWrapper>
        );

        await waitFor(() => {
            expect(screen.getByText('No unread notifications')).toBeInTheDocument();
            expect(screen.getByText("You're all caught up!")).toBeInTheDocument();
        });
    });

    test('handles loading state', () => {
        mockApi.get.mockImplementation(() => new Promise(() => { })); // Never resolves

        render(
            <TestWrapper>
                <KronixNotificationPanel />
            </TestWrapper>
        );

        expect(screen.getByRole('progressbar')).toBeInTheDocument();
    });

    test('handles error state', async () => {
        mockApi.get.mockRejectedValue(new Error('API Error'));

        render(
            <TestWrapper>
                <KronixNotificationPanel />
            </TestWrapper>
        );

        await waitFor(() => {
            expect(screen.getByText('Failed to load notifications')).toBeInTheDocument();
        });
    });
});

describe('KronixNotificationBadge', () => {
    beforeEach(() => {
        mockApi.get.mockResolvedValue({ data: mockUnreadCount });
    });

    afterEach(() => {
        jest.clearAllMocks();
    });

    test('renders notification badge with count', async () => {
        const mockOnClick = jest.fn();

        render(
            <TestWrapper>
                <KronixNotificationBadge onClick={mockOnClick} />
            </TestWrapper>
        );

        await waitFor(() => {
            expect(screen.getByText('2')).toBeInTheDocument();
        });

        fireEvent.click(screen.getByRole('button'));
        expect(mockOnClick).toHaveBeenCalled();
    });

    test('hides badge when no unread notifications', async () => {
        mockApi.get.mockResolvedValue({ data: { unread_count: 0 } });

        render(
            <TestWrapper>
                <KronixNotificationBadge />
            </TestWrapper>
        );

        await waitFor(() => {
            expect(screen.queryByText('0')).not.toBeInTheDocument();
        });
    });
});

describe('KronixNotificationDrawer', () => {
    beforeEach(() => {
        mockApi.get.mockImplementation((url) => {
            if (url.includes('unread-count')) {
                return Promise.resolve({ data: mockUnreadCount });
            }
            return Promise.resolve({ data: mockNotifications });
        });
    });

    afterEach(() => {
        jest.clearAllMocks();
    });

    test('renders notification drawer', async () => {
        const mockOnClose = jest.fn();

        render(
            <TestWrapper>
                <KronixNotificationDrawer opened={true} onClose={mockOnClose} />
            </TestWrapper>
        );

        expect(screen.getByText('Notifications')).toBeInTheDocument();

        await waitFor(() => {
            expect(screen.getByText('Stock for Test Resistor is below critical threshold')).toBeInTheDocument();
        });
    });

    test('closes drawer when close button is clicked', () => {
        const mockOnClose = jest.fn();

        render(
            <TestWrapper>
                <KronixNotificationDrawer opened={true} onClose={mockOnClose} />
            </TestWrapper>
        );

        fireEvent.click(screen.getByLabelText('Close'));
        expect(mockOnClose).toHaveBeenCalled();
    });
});

describe('Mobile Responsiveness', () => {
    beforeEach(() => {
        mockApi.get.mockImplementation((url) => {
            if (url.includes('unread-count')) {
                return Promise.resolve({ data: mockUnreadCount });
            }
            return Promise.resolve({ data: mockNotifications });
        });
    });

    test('adapts to mobile viewport', async () => {
        // Mock mobile viewport
        Object.defineProperty(window, 'innerWidth', {
            writable: true,
            configurable: true,
            value: 375,
        });

        render(
            <TestWrapper>
                <KronixNotificationPanel compact={true} />
            </TestWrapper>
        );

        await waitFor(() => {
            expect(screen.getByText('Notifications')).toBeInTheDocument();
        });
    });

    test('touch interactions work on mobile', async () => {
        render(
            <TestWrapper>
                <KronixNotificationPanel />
            </TestWrapper>
        );

        await waitFor(() => {
            expect(screen.getByText('Stock for Test Resistor is below critical threshold')).toBeInTheDocument();
        });

        // Simulate touch interaction
        const markReadButtons = screen.getAllByLabelText('Mark as read');
        fireEvent.touchStart(markReadButtons[0]);
        fireEvent.touchEnd(markReadButtons[0]);
        fireEvent.click(markReadButtons[0]);

        await waitFor(() => {
            expect(mockApi.post).toHaveBeenCalledWith(
                '/api/notifications/notifications/mark-read/',
                { notification_ids: [1] }
            );
        });
    });
});

export { TestWrapper, mockNotifications, mockUnreadCount };