import { t } from '@lingui/core/macro';
import { render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MantineProvider } from '@mantine/core';
import { BrowserRouter } from 'react-router-dom';

import KronixDashboardPage from '../../../pages/KronixDashboard';
import { ApiContext } from '../../../contexts/ApiContext';

// Mock API context
const mockApi = {
    get: jest.fn(),
    post: jest.fn(),
    patch: jest.fn(),
    delete: jest.fn(),
};

const mockDashboardData = {
    timestamp: new Date().toISOString(),
    monthly_inward: [
        {
            month: '2024-01',
            month_name: 'January 2024',
            count: 15,
            quantity: 250
        },
        {
            month: '2024-02',
            month_name: 'February 2024',
            count: 20,
            quantity: 300
        }
    ],
    monthly_outward: [
        {
            month: '2024-01',
            month_name: 'January 2024',
            count: 12,
            quantity: 180
        },
        {
            month: '2024-02',
            month_name: 'February 2024',
            count: 18,
            quantity: 220
        }
    ],
    low_stock_items: [
        {
            part_id: 1,
            part_name: 'Test Resistor',
            part_description: '10K Ohm resistor',
            part_ipn: 'R001',
            current_stock: 25,
            critical_threshold: 50,
            stock_deficit: 25,
            category_name: 'Electronics',
            datasheet_link: 'https://example.com/datasheet.pdf'
        }
    ],
    old_stock_items: [
        {
            part_id: 2,
            part_name: 'Old Capacitor',
            part_description: '100uF capacitor',
            part_ipn: 'C001',
            current_stock: 100,
            last_outward_date: '2023-06-01T00:00:00Z',
            days_since_movement: 120,
            category_name: 'Electronics',
            datasheet_link: 'https://example.com/capacitor.pdf'
        }
    ],
    summary_stats: {
        total_active_parts: 150,
        low_stock_count: 5,
        old_stock_count: 8,
        total_transactions: 1250,
        recent_transactions_30d: 45,
        low_stock_percentage: 3.3,
        old_stock_percentage: 5.3
    }
};

/**
 * Test wrapper component for Kronix Dashboard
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

describe('KronixDashboard', () => {
    beforeEach(() => {
        mockApi.get.mockResolvedValue({ data: mockDashboardData });
    });

    afterEach(() => {
        jest.clearAllMocks();
    });

    test('renders dashboard title', async () => {
        render(
            <TestWrapper>
                <KronixDashboardPage />
            </TestWrapper>
        );

        expect(screen.getByText('Kronix LIMS Dashboard')).toBeInTheDocument();
        expect(screen.getByText('Laboratory Inventory Management System Overview')).toBeInTheDocument();
    });

    test('displays summary statistics', async () => {
        render(
            <TestWrapper>
                <KronixDashboardPage />
            </TestWrapper>
        );

        await waitFor(() => {
            expect(screen.getByText('Total Active Parts')).toBeInTheDocument();
            expect(screen.getByText('150')).toBeInTheDocument();
            expect(screen.getByText('Low Stock Items')).toBeInTheDocument();
            expect(screen.getByText('5')).toBeInTheDocument();
        });
    });

    test('displays chart sections', async () => {
        render(
            <TestWrapper>
                <KronixDashboardPage />
            </TestWrapper>
        );

        await waitFor(() => {
            expect(screen.getByText('Monthly Inward Transactions')).toBeInTheDocument();
            expect(screen.getByText('Monthly Outward Transactions')).toBeInTheDocument();
        });
    });

    test('displays alert sections', async () => {
        render(
            <TestWrapper>
                <KronixDashboardPage />
            </TestWrapper>
        );

        await waitFor(() => {
            expect(screen.getByText('Low Stock Alerts')).toBeInTheDocument();
            expect(screen.getByText('Old Stock Items')).toBeInTheDocument();
        });
    });

    test('handles loading state', () => {
        mockApi.get.mockImplementation(() => new Promise(() => { })); // Never resolves

        render(
            <TestWrapper>
                <KronixDashboardPage />
            </TestWrapper>
        );

        expect(screen.getByRole('progressbar')).toBeInTheDocument();
    });

    test('handles error state', async () => {
        mockApi.get.mockRejectedValue(new Error('API Error'));

        render(
            <TestWrapper>
                <KronixDashboardPage />
            </TestWrapper>
        );

        await waitFor(() => {
            expect(screen.getByText('Failed to load chart data')).toBeInTheDocument();
        });
    });

    test('calls refresh when refresh button is clicked', async () => {
        render(
            <TestWrapper>
                <KronixDashboardPage />
            </TestWrapper>
        );

        const refreshButton = screen.getByLabelText('Refresh Dashboard');
        refreshButton.click();

        // Should call the API again
        await waitFor(() => {
            expect(mockApi.get).toHaveBeenCalledTimes(2);
        });
    });
});

/**
 * Integration test for responsive design
 */
describe('KronixDashboard Responsive Design', () => {
    beforeEach(() => {
        mockApi.get.mockResolvedValue({ data: mockDashboardData });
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
                <KronixDashboardPage />
            </TestWrapper>
        );

        await waitFor(() => {
            const grid = screen.getByRole('main');
            expect(grid).toBeInTheDocument();
        });
    });

    test('adapts to tablet viewport', async () => {
        // Mock tablet viewport
        Object.defineProperty(window, 'innerWidth', {
            writable: true,
            configurable: true,
            value: 768,
        });

        render(
            <TestWrapper>
                <KronixDashboardPage />
            </TestWrapper>
        );

        await waitFor(() => {
            const grid = screen.getByRole('main');
            expect(grid).toBeInTheDocument();
        });
    });

    test('adapts to desktop viewport', async () => {
        // Mock desktop viewport
        Object.defineProperty(window, 'innerWidth', {
            writable: true,
            configurable: true,
            value: 1200,
        });

        render(
            <TestWrapper>
                <KronixDashboardPage />
            </TestWrapper>
        );

        await waitFor(() => {
            const grid = screen.getByRole('main');
            expect(grid).toBeInTheDocument();
        });
    });
});

export { TestWrapper, mockDashboardData };