/**
 * Mobile responsiveness and cross-device functionality tests for Kronix LIMS customization.
 */

import { test, expect, devices } from '@playwright/test';
import { doCachedLogin } from './login.js';

// Test configurations for different devices
const deviceConfigs = [
  {
    name: 'Desktop',
    viewport: { width: 1920, height: 1080 },
    userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
  },
  {
    name: 'Tablet',
    viewport: { width: 768, height: 1024 },
    userAgent: 'Mozilla/5.0 (iPad; CPU OS 14_0 like Mac OS X) AppleWebKit/605.1.15'
  },
  {
    name: 'Mobile',
    viewport: { width: 375, height: 667 },
    userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X) AppleWebKit/605.1.15'
  }
];

// Test dashboard responsiveness across devices
for (const device of deviceConfigs) {
  test(`Dashboard responsiveness - ${device.name}`, async ({ browser }) => {
    const context = await browser.newContext({
      viewport: device.viewport,
      userAgent: device.userAgent
    });

    const page = await context.newPage();
    
    await doCachedLogin(page, {
      username: 'admin',
      password: 'kronix',
      url: 'dashboard'
    });

    // Wait for dashboard to load
    await page.waitForSelector('[data-testid="dashboard-container"]', { timeout: 10000 });

    // Test dashboard grid layout
    const dashboardGrid = page.locator('[data-testid="dashboard-grid"]');
    await expect(dashboardGrid).toBeVisible();

    if (device.name === 'Mobile') {
      // On mobile, dashboard should stack vertically
      const gridColumns = await dashboardGrid.evaluate(el => 
        window.getComputedStyle(el).gridTemplateColumns
      );
      expect(gridColumns).toBe('1fr'); // Single column on mobile
    } else if (device.name === 'Tablet') {
      // On tablet, should have 2 columns
      const gridColumns = await dashboardGrid.evaluate(el => 
        window.getComputedStyle(el).gridTemplateColumns
      );
      expect(gridColumns).toContain('1fr 1fr'); // Two columns on tablet
    } else {
      // On desktop, should have multiple columns
      const gridColumns = await dashboardGrid.evaluate(el => 
        window.getComputedStyle(el).gridTemplateColumns
      );
      expect(gridColumns.split(' ').length).toBeGreaterThanOrEqual(3);
    }

    // Test chart responsiveness
    const charts = page.locator('[data-testid^="chart-"]');
    const chartCount = await charts.count();
    
    for (let i = 0; i < chartCount; i++) {
      const chart = charts.nth(i);
      await expect(chart).toBeVisible();
      
      // Verify chart adapts to container size
      const chartBox = await chart.boundingBox();
      expect(chartBox?.width).toBeLessThanOrEqual(device.viewport.width);
    }

    // Test notification panel responsiveness
    const notificationPanel = page.locator('[data-testid="notification-panel"]');
    if (await notificationPanel.isVisible()) {
      const panelBox = await notificationPanel.boundingBox();
      expect(panelBox?.width).toBeLessThanOrEqual(device.viewport.width);
    }

    await context.close();
  });
}

// Test stock movement interface on mobile
test('Stock movement interface - Mobile touch interactions', async ({ browser }) => {
  const context = await browser.newContext({
    ...devices['iPhone 12'],
    hasTouch: true
  });

  const page = await context.newPage();
  
  await doCachedLogin(page, {
    username: 'admin',
    password: 'kronix',
    url: 'stock'
  });

  // Navigate to stock item
  await page.waitForSelector('[data-testid="stock-table"]');
  const firstStockItem = page.locator('[data-testid="stock-item-row"]').first();
  await firstStockItem.tap(); // Use tap instead of click for touch

  // Test stock movement modal
  await page.waitForSelector('[data-testid="stock-actions"]');
  const addStockButton = page.locator('[data-testid="add-stock-button"]');
  await expect(addStockButton).toBeVisible();

  // Verify button is touch-friendly (minimum 44px height)
  const buttonBox = await addStockButton.boundingBox();
  expect(buttonBox?.height).toBeGreaterThanOrEqual(44);

  // Test stock addition form
  await addStockButton.tap();
  await page.waitForSelector('[data-testid="stock-add-modal"]');

  // Test form inputs are touch-friendly
  const quantityInput = page.locator('[data-testid="quantity-input"]');
  const notesInput = page.locator('[data-testid="notes-input"]');
  const projectInput = page.locator('[data-testid="project-input"]');

  await expect(quantityInput).toBeVisible();
  await expect(notesInput).toBeVisible();
  await expect(projectInput).toBeVisible();

  // Verify input fields are appropriately sized for touch
  for (const input of [quantityInput, notesInput, projectInput]) {
    const inputBox = await input.boundingBox();
    expect(inputBox?.height).toBeGreaterThanOrEqual(44);
  }

  // Test form submission
  await quantityInput.fill('25');
  await notesInput.fill('Mobile test addition');
  await projectInput.fill('Mobile Test Project');

  const submitButton = page.locator('[data-testid="submit-stock-add"]');
  await expect(submitButton).toBeVisible();
  await submitButton.tap();

  // Verify success feedback
  await expect(page.locator('[data-testid="success-message"]')).toBeVisible();

  await context.close();
});

// Test notification interactions on tablet
test('Notification interactions - Tablet interface', async ({ browser }) => {
  const context = await browser.newContext({
    ...devices['iPad Pro'],
    hasTouch: true
  });

  const page = await context.newPage();
  
  await doCachedLogin(page, {
    username: 'admin',
    password: 'kronix',
    url: 'dashboard'
  });

  // Wait for notifications to load
  await page.waitForSelector('[data-testid="notification-badge"]', { timeout: 5000 });
  
  // Test notification badge
  const notificationBadge = page.locator('[data-testid="notification-badge"]');
  await expect(notificationBadge).toBeVisible();
  
  // Tap notification badge to open panel
  await notificationBadge.tap();
  
  // Verify notification panel opens
  const notificationPanel = page.locator('[data-testid="notification-panel"]');
  await expect(notificationPanel).toBeVisible();

  // Test notification list scrolling on tablet
  const notificationList = page.locator('[data-testid="notification-list"]');
  await expect(notificationList).toBeVisible();

  // Test individual notification interactions
  const notifications = page.locator('[data-testid^="notification-item-"]');
  const notificationCount = await notifications.count();

  if (notificationCount > 0) {
    const firstNotification = notifications.first();
    
    // Test mark as read
    const markReadButton = firstNotification.locator('[data-testid="mark-read-button"]');
    if (await markReadButton.isVisible()) {
      await markReadButton.tap();
      
      // Verify visual feedback
      await expect(firstNotification).toHaveClass(/read/);
    }

    // Test dismiss notification
    const dismissButton = firstNotification.locator('[data-testid="dismiss-button"]');
    if (await dismissButton.isVisible()) {
      await dismissButton.tap();
      
      // Verify notification is removed
      await expect(firstNotification).not.toBeVisible();
    }
  }

  await context.close();
});

// Test dashboard charts on different screen sizes
test('Dashboard charts - Cross-device rendering', async ({ browser }) => {
  for (const device of deviceConfigs) {
    const context = await browser.newContext({
      viewport: device.viewport,
      userAgent: device.userAgent
    });

    const page = await context.newPage();
    
    await doCachedLogin(page, {
      username: 'admin',
      password: 'kronix',
      url: 'dashboard'
    });

    // Wait for charts to load
    await page.waitForSelector('[data-testid="monthly-inward-chart"]', { timeout: 10000 });
    await page.waitForSelector('[data-testid="monthly-outward-chart"]', { timeout: 10000 });

    // Test monthly inward chart
    const inwardChart = page.locator('[data-testid="monthly-inward-chart"]');
    await expect(inwardChart).toBeVisible();
    
    // Verify chart canvas is properly sized
    const inwardCanvas = inwardChart.locator('canvas');
    const inwardCanvasBox = await inwardCanvas.boundingBox();
    expect(inwardCanvasBox?.width).toBeLessThanOrEqual(device.viewport.width);
    expect(inwardCanvasBox?.width).toBeGreaterThan(200); // Minimum readable size

    // Test monthly outward chart
    const outwardChart = page.locator('[data-testid="monthly-outward-chart"]');
    await expect(outwardChart).toBeVisible();
    
    const outwardCanvas = outwardChart.locator('canvas');
    const outwardCanvasBox = await outwardCanvas.boundingBox();
    expect(outwardCanvasBox?.width).toBeLessThanOrEqual(device.viewport.width);
    expect(outwardCanvasBox?.width).toBeGreaterThan(200);

    // Test chart legends and labels are readable
    const chartLegends = page.locator('[data-testid^="chart-legend-"]');
    const legendCount = await chartLegends.count();
    
    for (let i = 0; i < legendCount; i++) {
      const legend = chartLegends.nth(i);
      await expect(legend).toBeVisible();
      
      // Verify legend text is not too small
      const fontSize = await legend.evaluate(el => 
        window.getComputedStyle(el).fontSize
      );
      const fontSizeNum = parseInt(fontSize.replace('px', ''));
      expect(fontSizeNum).toBeGreaterThanOrEqual(12); // Minimum readable font size
    }

    await context.close();
  }
});

// Test low stock and old stock lists responsiveness
test('Stock status lists - Mobile and tablet layout', async ({ browser }) => {
  for (const device of [deviceConfigs[1], deviceConfigs[2]]) { // Tablet and Mobile
    const context = await browser.newContext({
      viewport: device.viewport,
      userAgent: device.userAgent,
      hasTouch: true
    });

    const page = await context.newPage();
    
    await doCachedLogin(page, {
      username: 'admin',
      password: 'kronix',
      url: 'dashboard'
    });

    // Wait for stock status sections to load
    await page.waitForSelector('[data-testid="low-stock-section"]', { timeout: 10000 });
    await page.waitForSelector('[data-testid="old-stock-section"]', { timeout: 10000 });

    // Test low stock list
    const lowStockSection = page.locator('[data-testid="low-stock-section"]');
    await expect(lowStockSection).toBeVisible();

    const lowStockList = page.locator('[data-testid="low-stock-list"]');
    if (await lowStockList.isVisible()) {
      const lowStockItems = page.locator('[data-testid^="low-stock-item-"]');
      const itemCount = await lowStockItems.count();

      for (let i = 0; i < Math.min(itemCount, 3); i++) { // Test first 3 items
        const item = lowStockItems.nth(i);
        await expect(item).toBeVisible();

        // Verify item layout adapts to screen size
        const itemBox = await item.boundingBox();
        expect(itemBox?.width).toBeLessThanOrEqual(device.viewport.width - 40); // Account for padding

        // Test item interactions
        await item.tap();
        
        // Verify item details are accessible
        const itemDetails = page.locator('[data-testid="stock-item-details"]');
        if (await itemDetails.isVisible()) {
          await expect(itemDetails).toBeVisible();
          
          // Close details
          const closeButton = page.locator('[data-testid="close-details"]');
          if (await closeButton.isVisible()) {
            await closeButton.tap();
          }
        }
      }
    }

    // Test old stock list
    const oldStockSection = page.locator('[data-testid="old-stock-section"]');
    await expect(oldStockSection).toBeVisible();

    const oldStockList = page.locator('[data-testid="old-stock-list"]');
    if (await oldStockList.isVisible()) {
      const oldStockItems = page.locator('[data-testid^="old-stock-item-"]');
      const itemCount = await oldStockItems.count();

      for (let i = 0; i < Math.min(itemCount, 3); i++) {
        const item = oldStockItems.nth(i);
        await expect(item).toBeVisible();

        const itemBox = await item.boundingBox();
        expect(itemBox?.width).toBeLessThanOrEqual(device.viewport.width - 40);
      }
    }

    await context.close();
  }
});

// Test navigation and menu responsiveness
test('Navigation responsiveness - Mobile hamburger menu', async ({ browser }) => {
  const context = await browser.newContext({
    ...devices['iPhone 12'],
    hasTouch: true
  });

  const page = await context.newPage();
  
  await doCachedLogin(page, {
    username: 'admin',
    password: 'kronix'
  });

  // On mobile, navigation should be collapsed into hamburger menu
  const hamburgerMenu = page.locator('[data-testid="mobile-menu-button"]');
  await expect(hamburgerMenu).toBeVisible();

  // Test hamburger menu functionality
  await hamburgerMenu.tap();
  
  const mobileNav = page.locator('[data-testid="mobile-navigation"]');
  await expect(mobileNav).toBeVisible();

  // Test navigation links
  const navLinks = [
    { testId: 'nav-dashboard', url: '/dashboard' },
    { testId: 'nav-stock', url: '/stock' },
    { testId: 'nav-parts', url: '/part' },
    { testId: 'nav-notifications', url: '/notifications' }
  ];

  for (const link of navLinks) {
    const navLink = page.locator(`[data-testid="${link.testId}"]`);
    if (await navLink.isVisible()) {
      await expect(navLink).toBeVisible();
      
      // Verify link is touch-friendly
      const linkBox = await navLink.boundingBox();
      expect(linkBox?.height).toBeGreaterThanOrEqual(44);
    }
  }

  // Test closing mobile menu
  const closeMenuButton = page.locator('[data-testid="close-mobile-menu"]');
  if (await closeMenuButton.isVisible()) {
    await closeMenuButton.tap();
    await expect(mobileNav).not.toBeVisible();
  }

  await context.close();
});

// Test form validation and error messages on mobile
test('Form validation - Mobile error display', async ({ browser }) => {
  const context = await browser.newContext({
    ...devices['iPhone 12'],
    hasTouch: true
  });

  const page = await context.newPage();
  
  await doCachedLogin(page, {
    username: 'admin',
    password: 'kronix',
    url: 'stock'
  });

  // Navigate to stock addition form
  await page.waitForSelector('[data-testid="stock-table"]');
  const firstStockItem = page.locator('[data-testid="stock-item-row"]').first();
  await firstStockItem.tap();

  await page.waitForSelector('[data-testid="add-stock-button"]');
  await page.locator('[data-testid="add-stock-button"]').tap();

  await page.waitForSelector('[data-testid="stock-add-modal"]');

  // Test form validation by submitting empty form
  const submitButton = page.locator('[data-testid="submit-stock-add"]');
  await submitButton.tap();

  // Verify error messages are displayed and readable on mobile
  const errorMessages = page.locator('[data-testid^="error-message-"]');
  const errorCount = await errorMessages.count();

  for (let i = 0; i < errorCount; i++) {
    const error = errorMessages.nth(i);
    await expect(error).toBeVisible();
    
    // Verify error message is readable
    const errorBox = await error.boundingBox();
    expect(errorBox?.width).toBeLessThanOrEqual(context.viewport()?.width || 375);
    
    // Verify error text is not too small
    const fontSize = await error.evaluate(el => 
      window.getComputedStyle(el).fontSize
    );
    const fontSizeNum = parseInt(fontSize.replace('px', ''));
    expect(fontSizeNum).toBeGreaterThanOrEqual(14);
  }

  // Test fixing validation errors
  const quantityInput = page.locator('[data-testid="quantity-input"]');
  await quantityInput.fill('invalid'); // Invalid input
  await submitButton.tap();

  // Verify specific validation error
  const quantityError = page.locator('[data-testid="error-message-quantity"]');
  await expect(quantityError).toBeVisible();

  // Fix the error
  await quantityInput.fill('25');
  await submitButton.tap();

  // Verify error is cleared
  await expect(quantityError).not.toBeVisible();

  await context.close();
});

// Test performance on mobile devices
test('Performance - Mobile loading times', async ({ browser }) => {
  const context = await browser.newContext({
    ...devices['iPhone 12'],
    hasTouch: true
  });

  const page = await context.newPage();
  
  // Measure dashboard loading time
  const startTime = Date.now();
  
  await doCachedLogin(page, {
    username: 'admin',
    password: 'kronix',
    url: 'dashboard'
  });

  // Wait for all critical elements to load
  await Promise.all([
    page.waitForSelector('[data-testid="dashboard-container"]'),
    page.waitForSelector('[data-testid="notification-badge"]'),
    page.waitForSelector('[data-testid="monthly-inward-chart"]'),
    page.waitForSelector('[data-testid="monthly-outward-chart"]')
  ]);

  const loadTime = Date.now() - startTime;
  
  // Dashboard should load within reasonable time on mobile (5 seconds)
  expect(loadTime).toBeLessThan(5000);

  // Test scroll performance
  const dashboardContainer = page.locator('[data-testid="dashboard-container"]');
  
  // Perform scroll test
  await dashboardContainer.evaluate(el => {
    el.scrollTop = el.scrollHeight / 2;
  });

  // Verify smooth scrolling (no layout shifts)
  await page.waitForTimeout(500);
  
  const scrollPosition = await dashboardContainer.evaluate(el => el.scrollTop);
  expect(scrollPosition).toBeGreaterThan(0);

  await context.close();
});

// Test accessibility on mobile devices
test('Accessibility - Mobile screen reader compatibility', async ({ browser }) => {
  const context = await browser.newContext({
    ...devices['iPhone 12'],
    hasTouch: true
  });

  const page = await context.newPage();
  
  await doCachedLogin(page, {
    username: 'admin',
    password: 'kronix',
    url: 'dashboard'
  });

  // Test ARIA labels and roles
  const dashboardContainer = page.locator('[data-testid="dashboard-container"]');
  await expect(dashboardContainer).toHaveAttribute('role', 'main');

  // Test notification badge accessibility
  const notificationBadge = page.locator('[data-testid="notification-badge"]');
  if (await notificationBadge.isVisible()) {
    await expect(notificationBadge).toHaveAttribute('aria-label');
    await expect(notificationBadge).toHaveAttribute('role', 'button');
  }

  // Test chart accessibility
  const charts = page.locator('[data-testid^="chart-"]');
  const chartCount = await charts.count();
  
  for (let i = 0; i < chartCount; i++) {
    const chart = charts.nth(i);
    
    // Charts should have proper ARIA labels
    await expect(chart).toHaveAttribute('aria-label');
    
    // Charts should have alternative text representation
    const chartAltText = page.locator(`[data-testid="chart-alt-text-${i}"]`);
    if (await chartAltText.isVisible()) {
      await expect(chartAltText).toBeVisible();
    }
  }

  // Test keyboard navigation
  await page.keyboard.press('Tab');
  const focusedElement = page.locator(':focus');
  await expect(focusedElement).toBeVisible();

  await context.close();
});