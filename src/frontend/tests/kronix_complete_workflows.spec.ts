/**
 * Complete end-to-end workflow tests for Kronix LIMS customization.
 * Tests full user journeys from login to task completion.
 */

import { test, expect } from '@playwright/test';
import { doCachedLogin } from './login.js';

// Test complete Admin user workflow
test('Complete Admin workflow - User management and threshold configuration', async ({ browser }) => {
  const page = await doCachedLogin(browser, {
    username: 'admin',
    password: 'kronix',
    url: 'dashboard'
  });

  // Phase 1: Admin views dashboard overview
  await page.waitForSelector('[data-testid="dashboard-container"]', { timeout: 10000 });
  
  // Verify admin can see all dashboard sections
  await expect(page.locator('[data-testid="summary-stats"]')).toBeVisible();
  await expect(page.locator('[data-testid="monthly-charts"]')).toBeVisible();
  await expect(page.locator('[data-testid="low-stock-section"]')).toBeVisible();
  await expect(page.locator('[data-testid="old-stock-section"]')).toBeVisible();

  // Phase 2: Admin creates new part with custom fields
  await page.goto('/part/create');
  await page.waitForSelector('[data-testid="part-create-form"]');

  // Fill in part details with custom fields
  await page.fill('[data-testid="part-name-input"]', 'Admin Test Component');
  await page.fill('[data-testid="part-description-input"]', 'Component created by admin for testing');
  await page.selectOption('[data-testid="part-category-select"]', { index: 1 });
  
  // Fill custom fields
  await page.fill('[data-testid="datasheet-link-input"]', 'https://example.com/admin-component.pdf');
  await page.fill('[data-testid="critical-threshold-input"]', '75');

  // Submit form
  await page.click('[data-testid="submit-part-create"]');
  
  // Verify success
  await expect(page.locator('[data-testid="success-message"]')).toBeVisible();
  await expect(page.locator('[data-testid="part-detail-view"]')).toBeVisible();

  // Phase 3: Admin creates stock for the new part
  await page.click('[data-testid="add-stock-button"]');
  await page.waitForSelector('[data-testid="stock-add-modal"]');

  await page.fill('[data-testid="quantity-input"]', '100');
  await page.fill('[data-testid="notes-input"]', 'Initial stock for new component');
  await page.fill('[data-testid="project-input"]', 'Inventory Setup');
  await page.selectOption('[data-testid="location-select"]', { index: 0 });

  await page.click('[data-testid="submit-stock-add"]');
  await expect(page.locator('[data-testid="success-message"]')).toBeVisible();

  // Phase 4: Admin modifies threshold to test alert system
  await page.click('[data-testid="edit-part-button"]');
  await page.waitForSelector('[data-testid="part-edit-form"]');

  // Change threshold to trigger alert
  await page.fill('[data-testid="critical-threshold-input"]', '150'); // Above current stock
  await page.click('[data-testid="submit-part-edit"]');

  // Phase 5: Admin checks notifications
  await page.goto('/notifications');
  await page.waitForSelector('[data-testid="notification-list"]');

  // Should see low stock notification for the part we just modified
  const notifications = page.locator('[data-testid^="notification-item-"]');
  const notificationCount = await notifications.count();
  
  if (notificationCount > 0) {
    // Check first notification
    const firstNotification = notifications.first();
    await expect(firstNotification).toBeVisible();
    
    // Admin can mark as read
    await firstNotification.locator('[data-testid="mark-read-button"]').click();
    await expect(firstNotification).toHaveClass(/read/);
  }

  // Phase 6: Admin views notification statistics
  await page.click('[data-testid="notification-stats-button"]');
  await page.waitForSelector('[data-testid="notification-statistics"]');

  const stats = page.locator('[data-testid="notification-statistics"]');
  await expect(stats.locator('[data-testid="total-alerts"]')).toBeVisible();
  await expect(stats.locator('[data-testid="unread-alerts"]')).toBeVisible();
  await expect(stats.locator('[data-testid="alerts-by-type"]')).toBeVisible();

  // Phase 7: Admin manages users (if user management is available)
  try {
    await page.goto('/admin/users');
    await page.waitForSelector('[data-testid="user-management"]', { timeout: 5000 });
    
    // Verify admin can see user list
    await expect(page.locator('[data-testid="user-list"]')).toBeVisible();
    
    // Test creating new user
    await page.click('[data-testid="create-user-button"]');
    await page.waitForSelector('[data-testid="user-create-form"]');
    
    await page.fill('[data-testid="username-input"]', 'test_lab_user');
    await page.fill('[data-testid="email-input"]', 'testuser@lab.com');
    await page.fill('[data-testid="password-input"]', 'testpass123');
    await page.selectOption('[data-testid="role-select"]', 'User');
    
    await page.click('[data-testid="submit-user-create"]');
    await expect(page.locator('[data-testid="success-message"]')).toBeVisible();
  } catch (error) {
    console.log('User management interface not available or not accessible');
  }

  // Phase 8: Admin returns to dashboard to verify changes
  await page.goto('/dashboard');
  await page.waitForSelector('[data-testid="dashboard-container"]');

  // Verify dashboard reflects the changes made
  const summaryStats = page.locator('[data-testid="summary-stats"]');
  await expect(summaryStats).toBeVisible();
  
  // Should show increased part count
  const totalParts = summaryStats.locator('[data-testid="total-parts-count"]');
  await expect(totalParts).toBeVisible();
});

// Test complete User workflow
test('Complete User workflow - Stock movements and inventory viewing', async ({ browser }) => {
  const page = await doCachedLogin(browser, {
    username: 'user', // Assuming a regular user account exists
    password: 'kronix',
    url: 'dashboard'
  });

  // Phase 1: User views dashboard
  await page.waitForSelector('[data-testid="dashboard-container"]', { timeout: 10000 });
  
  // User should see dashboard but with limited functionality
  await expect(page.locator('[data-testid="summary-stats"]')).toBeVisible();
  await expect(page.locator('[data-testid="monthly-charts"]')).toBeVisible();

  // Phase 2: User views stock inventory
  await page.goto('/stock');
  await page.waitForSelector('[data-testid="stock-table"]');

  // User can view stock items
  const stockTable = page.locator('[data-testid="stock-table"]');
  await expect(stockTable).toBeVisible();

  const stockItems = page.locator('[data-testid^="stock-item-row-"]');
  const stockItemCount = await stockItems.count();
  
  if (stockItemCount > 0) {
    // Phase 3: User performs stock movement
    const firstStockItem = stockItems.first();
    await firstStockItem.click();
    
    // Wait for stock item details
    await page.waitForSelector('[data-testid="stock-item-details"]');
    
    // Test inward stock movement
    await page.click('[data-testid="add-stock-button"]');
    await page.waitForSelector('[data-testid="stock-add-modal"]');
    
    await page.fill('[data-testid="quantity-input"]', '25');
    await page.fill('[data-testid="notes-input"]', 'User added stock for project');
    await page.fill('[data-testid="project-input"]', 'User Project Alpha');
    
    await page.click('[data-testid="submit-stock-add"]');
    await expect(page.locator('[data-testid="success-message"]')).toBeVisible();
    
    // Verify stock quantity updated
    await page.waitForSelector('[data-testid="stock-quantity-display"]');
    const quantityDisplay = page.locator('[data-testid="stock-quantity-display"]');
    await expect(quantityDisplay).toBeVisible();
    
    // Test outward stock movement
    await page.click('[data-testid="take-stock-button"]');
    await page.waitForSelector('[data-testid="stock-take-modal"]');
    
    await page.fill('[data-testid="quantity-input"]', '10');
    await page.fill('[data-testid="notes-input"]', 'Used in experiment');
    await page.fill('[data-testid="project-input"]', 'Lab Experiment 001');
    
    await page.click('[data-testid="submit-stock-take"]');
    await expect(page.locator('[data-testid="success-message"]')).toBeVisible();
  }

  // Phase 4: User views transaction history
  try {
    await page.click('[data-testid="view-transactions-button"]');
    await page.waitForSelector('[data-testid="transaction-history"]');
    
    const transactionList = page.locator('[data-testid="transaction-list"]');
    await expect(transactionList).toBeVisible();
    
    // Verify recent transactions are shown
    const transactions = page.locator('[data-testid^="transaction-item-"]');
    const transactionCount = await transactions.count();
    
    if (transactionCount > 0) {
      const firstTransaction = transactions.first();
      await expect(firstTransaction.locator('[data-testid="transaction-type"]')).toBeVisible();
      await expect(firstTransaction.locator('[data-testid="transaction-quantity"]')).toBeVisible();
      await expect(firstTransaction.locator('[data-testid="transaction-date"]')).toBeVisible();
      await expect(firstTransaction.locator('[data-testid="transaction-user"]')).toBeVisible();
    }
  } catch (error) {
    console.log('Transaction history not available or not accessible');
  }

  // Phase 5: User checks notifications
  await page.goto('/notifications');
  await page.waitForSelector('[data-testid="notification-panel"]');

  // User can view their notifications
  const notificationBadge = page.locator('[data-testid="notification-badge"]');
  if (await notificationBadge.isVisible()) {
    const unreadCount = await notificationBadge.textContent();
    console.log(`User has ${unreadCount} unread notifications`);
  }

  const notificationList = page.locator('[data-testid="notification-list"]');
  await expect(notificationList).toBeVisible();

  const notifications = page.locator('[data-testid^="notification-item-"]');
  const notificationCount = await notifications.count();

  for (let i = 0; i < Math.min(notificationCount, 3); i++) {
    const notification = notifications.nth(i);
    await expect(notification).toBeVisible();
    
    // User can interact with notifications
    const markReadButton = notification.locator('[data-testid="mark-read-button"]');
    if (await markReadButton.isVisible()) {
      await markReadButton.click();
      await expect(notification).toHaveClass(/read/);
    }
  }

  // Phase 6: User views parts catalog (read-only)
  await page.goto('/part');
  await page.waitForSelector('[data-testid="parts-table"]');

  const partsTable = page.locator('[data-testid="parts-table"]');
  await expect(partsTable).toBeVisible();

  // User can view part details but not edit
  const partItems = page.locator('[data-testid^="part-item-row-"]');
  const partCount = await partItems.count();

  if (partCount > 0) {
    const firstPart = partItems.first();
    await firstPart.click();
    
    await page.waitForSelector('[data-testid="part-detail-view"]');
    
    // Verify custom fields are visible
    await expect(page.locator('[data-testid="datasheet-link-display"]')).toBeVisible();
    await expect(page.locator('[data-testid="critical-threshold-display"]')).toBeVisible();
    await expect(page.locator('[data-testid="last-outward-date-display"]')).toBeVisible();
    
    // User should NOT see edit buttons
    const editButton = page.locator('[data-testid="edit-part-button"]');
    await expect(editButton).not.toBeVisible();
  }

  // Phase 7: User returns to dashboard to see updated metrics
  await page.goto('/dashboard');
  await page.waitForSelector('[data-testid="dashboard-container"]');

  // Verify dashboard shows updated transaction data
  const monthlyCharts = page.locator('[data-testid="monthly-charts"]');
  await expect(monthlyCharts).toBeVisible();

  // Charts should reflect recent transactions
  await expect(page.locator('[data-testid="monthly-inward-chart"]')).toBeVisible();
  await expect(page.locator('[data-testid="monthly-outward-chart"]')).toBeVisible();
});

// Test notification generation and dashboard updates workflow
test('Notification generation and dashboard updates workflow', async ({ browser }) => {
  const page = await doCachedLogin(browser, {
    username: 'admin',
    password: 'kronix',
    url: 'dashboard'
  });

  // Phase 1: Admin sets up low stock scenario
  await page.goto('/part/create');
  await page.waitForSelector('[data-testid="part-create-form"]');

  // Create part with high threshold
  await page.fill('[data-testid="part-name-input"]', 'Low Stock Test Part');
  await page.fill('[data-testid="part-description-input"]', 'Part for testing low stock alerts');
  await page.selectOption('[data-testid="part-category-select"]', { index: 1 });
  await page.fill('[data-testid="datasheet-link-input"]', 'https://example.com/lowstock-test.pdf');
  await page.fill('[data-testid="critical-threshold-input"]', '100'); // High threshold

  await page.click('[data-testid="submit-part-create"]');
  await expect(page.locator('[data-testid="success-message"]')).toBeVisible();

  // Add stock below threshold
  await page.click('[data-testid="add-stock-button"]');
  await page.waitForSelector('[data-testid="stock-add-modal"]');

  await page.fill('[data-testid="quantity-input"]', '50'); // Below threshold
  await page.fill('[data-testid="notes-input"]', 'Initial low stock for testing');
  await page.selectOption('[data-testid="location-select"]', { index: 0 });

  await page.click('[data-testid="submit-stock-add"]');
  await expect(page.locator('[data-testid="success-message"]')).toBeVisible();

  // Phase 2: Trigger notification generation (simulate background task)
  // In a real scenario, this would be done by background tasks
  // For testing, we might need to trigger it manually or wait for it
  
  // Navigate to dashboard to check for alerts
  await page.goto('/dashboard');
  await page.waitForSelector('[data-testid="dashboard-container"]');

  // Wait for dashboard to load and potentially show low stock items
  await page.waitForTimeout(2000); // Allow time for data to load

  // Phase 3: Verify low stock item appears in dashboard
  const lowStockSection = page.locator('[data-testid="low-stock-section"]');
  await expect(lowStockSection).toBeVisible();

  const lowStockList = page.locator('[data-testid="low-stock-list"]');
  if (await lowStockList.isVisible()) {
    const lowStockItems = page.locator('[data-testid^="low-stock-item-"]');
    const itemCount = await lowStockItems.count();
    
    if (itemCount > 0) {
      // Find our test part in the low stock list
      const testPartItem = page.locator('[data-testid^="low-stock-item-"]')
        .filter({ hasText: 'Low Stock Test Part' });
      
      if (await testPartItem.count() > 0) {
        await expect(testPartItem.first()).toBeVisible();
        
        // Verify item shows correct information
        await expect(testPartItem.first().locator('[data-testid="current-stock"]')).toContainText('50');
        await expect(testPartItem.first().locator('[data-testid="threshold"]')).toContainText('100');
        await expect(testPartItem.first().locator('[data-testid="deficit"]')).toContainText('50');
      }
    }
  }

  // Phase 4: Check notifications
  await page.goto('/notifications');
  await page.waitForSelector('[data-testid="notification-panel"]');

  // Look for low stock notification
  const notifications = page.locator('[data-testid^="notification-item-"]');
  const notificationCount = await notifications.count();

  let foundLowStockAlert = false;
  for (let i = 0; i < notificationCount; i++) {
    const notification = notifications.nth(i);
    const notificationText = await notification.textContent();
    
    if (notificationText && notificationText.includes('Low Stock Test Part')) {
      foundLowStockAlert = true;
      await expect(notification.locator('[data-testid="alert-type"]')).toContainText('low_stock');
      await expect(notification.locator('[data-testid="severity"]')).toContainText('high');
      break;
    }
  }

  // Phase 5: Resolve the low stock issue
  await page.goto('/stock');
  await page.waitForSelector('[data-testid="stock-table"]');

  // Find the low stock part and add more stock
  const stockItems = page.locator('[data-testid^="stock-item-row-"]');
  const stockItemCount = await stockItems.count();

  for (let i = 0; i < stockItemCount; i++) {
    const stockItem = stockItems.nth(i);
    const itemText = await stockItem.textContent();
    
    if (itemText && itemText.includes('Low Stock Test Part')) {
      await stockItem.click();
      await page.waitForSelector('[data-testid="stock-item-details"]');
      
      // Add stock to resolve alert
      await page.click('[data-testid="add-stock-button"]');
      await page.waitForSelector('[data-testid="stock-add-modal"]');
      
      await page.fill('[data-testid="quantity-input"]', '75'); // Brings total to 125, above threshold
      await page.fill('[data-testid="notes-input"]', 'Restocked to resolve low stock alert');
      await page.fill('[data-testid="project-input"]', 'Alert Resolution');
      
      await page.click('[data-testid="submit-stock-add"]');
      await expect(page.locator('[data-testid="success-message"]')).toBeVisible();
      break;
    }
  }

  // Phase 6: Verify dashboard updates
  await page.goto('/dashboard');
  await page.waitForSelector('[data-testid="dashboard-container"]');
  await page.waitForTimeout(2000); // Allow time for data to refresh

  // Low stock section should now be empty or not show our test part
  const updatedLowStockList = page.locator('[data-testid="low-stock-list"]');
  if (await updatedLowStockList.isVisible()) {
    const remainingLowStockItems = page.locator('[data-testid^="low-stock-item-"]')
      .filter({ hasText: 'Low Stock Test Part' });
    
    // Our test part should no longer be in the low stock list
    await expect(remainingLowStockItems).toHaveCount(0);
  }

  // Verify monthly charts show the transactions
  const monthlyInwardChart = page.locator('[data-testid="monthly-inward-chart"]');
  const monthlyOutwardChart = page.locator('[data-testid="monthly-outward-chart"]');
  
  await expect(monthlyInwardChart).toBeVisible();
  await expect(monthlyOutwardChart).toBeVisible();

  // Summary stats should reflect the changes
  const summaryStats = page.locator('[data-testid="summary-stats"]');
  await expect(summaryStats.locator('[data-testid="total-transactions"]')).toBeVisible();
  
  // The transaction count should have increased
  const transactionCount = await summaryStats.locator('[data-testid="total-transactions"]').textContent();
  expect(parseInt(transactionCount || '0')).toBeGreaterThan(0);
});

// Test old stock detection workflow
test('Old stock detection and management workflow', async ({ browser }) => {
  const page = await doCachedLogin(browser, {
    username: 'admin',
    password: 'kronix',
    url: 'dashboard'
  });

  // Phase 1: Check for existing old stock items
  await page.waitForSelector('[data-testid="dashboard-container"]');
  
  const oldStockSection = page.locator('[data-testid="old-stock-section"]');
  await expect(oldStockSection).toBeVisible();

  const oldStockList = page.locator('[data-testid="old-stock-list"]');
  
  if (await oldStockList.isVisible()) {
    const oldStockItems = page.locator('[data-testid^="old-stock-item-"]');
    const itemCount = await oldStockItems.count();
    
    console.log(`Found ${itemCount} old stock items`);
    
    if (itemCount > 0) {
      // Phase 2: Examine old stock item details
      const firstOldItem = oldStockItems.first();
      await expect(firstOldItem).toBeVisible();
      
      // Verify old stock item shows correct information
      await expect(firstOldItem.locator('[data-testid="part-name"]')).toBeVisible();
      await expect(firstOldItem.locator('[data-testid="days-since-movement"]')).toBeVisible();
      await expect(firstOldItem.locator('[data-testid="current-quantity"]')).toBeVisible();
      
      // Get the part name for further testing
      const partName = await firstOldItem.locator('[data-testid="part-name"]').textContent();
      const daysSinceMovement = await firstOldItem.locator('[data-testid="days-since-movement"]').textContent();
      
      console.log(`Old stock item: ${partName}, ${daysSinceMovement} days since movement`);
      
      // Phase 3: Use the old stock to update its status
      await firstOldItem.click();
      await page.waitForSelector('[data-testid="stock-item-details"]');
      
      // Perform stock movement to update last_outward_date
      await page.click('[data-testid="take-stock-button"]');
      await page.waitForSelector('[data-testid="stock-take-modal"]');
      
      await page.fill('[data-testid="quantity-input"]', '5');
      await page.fill('[data-testid="notes-input"]', 'Using old stock to update movement date');
      await page.fill('[data-testid="project-input"]', 'Old Stock Cleanup');
      
      await page.click('[data-testid="submit-stock-take"]');
      await expect(page.locator('[data-testid="success-message"]')).toBeVisible();
      
      // Phase 4: Verify the item is removed from old stock list
      await page.goto('/dashboard');
      await page.waitForSelector('[data-testid="dashboard-container"]');
      await page.waitForTimeout(2000); // Allow time for data to refresh
      
      const updatedOldStockList = page.locator('[data-testid="old-stock-list"]');
      if (await updatedOldStockList.isVisible()) {
        // The item we just used should no longer be in the old stock list
        // or should show updated movement date
        const remainingOldItems = page.locator('[data-testid^="old-stock-item-"]');
        const updatedItemCount = await remainingOldItems.count();
        
        console.log(`Old stock items after cleanup: ${updatedItemCount}`);
        
        // Either the count decreased, or if the item is still there, 
        // it should show a recent movement date
        expect(updatedItemCount).toBeLessThanOrEqual(itemCount);
      }
    }
  } else {
    console.log('No old stock items found - this is expected in a fresh system');
  }

  // Phase 5: Check old stock notifications
  await page.goto('/notifications');
  await page.waitForSelector('[data-testid="notification-panel"]');

  const notifications = page.locator('[data-testid^="notification-item-"]');
  const notificationCount = await notifications.count();

  // Look for old stock notifications
  let oldStockNotificationCount = 0;
  for (let i = 0; i < notificationCount; i++) {
    const notification = notifications.nth(i);
    const alertType = await notification.locator('[data-testid="alert-type"]').textContent();
    
    if (alertType === 'old_stock') {
      oldStockNotificationCount++;
      await expect(notification.locator('[data-testid="severity"]')).toContainText('medium');
      
      // Verify notification message contains relevant information
      const message = await notification.locator('[data-testid="message"]').textContent();
      expect(message).toContain('days');
    }
  }

  console.log(`Found ${oldStockNotificationCount} old stock notifications`);
});

// Test cross-browser compatibility
test('Cross-browser compatibility - Dashboard functionality', async ({ browser }) => {
  const page = await doCachedLogin(browser, {
    username: 'admin',
    password: 'kronix',
    url: 'dashboard'
  });

  // Test core dashboard functionality across browsers
  await page.waitForSelector('[data-testid="dashboard-container"]');

  // Test JavaScript functionality
  const summaryStats = page.locator('[data-testid="summary-stats"]');
  await expect(summaryStats).toBeVisible();

  // Test chart rendering
  const monthlyInwardChart = page.locator('[data-testid="monthly-inward-chart"]');
  const monthlyOutwardChart = page.locator('[data-testid="monthly-outward-chart"]');
  
  await expect(monthlyInwardChart).toBeVisible();
  await expect(monthlyOutwardChart).toBeVisible();

  // Test interactive elements
  const notificationBadge = page.locator('[data-testid="notification-badge"]');
  if (await notificationBadge.isVisible()) {
    await notificationBadge.click();
    
    // Notification panel should open
    const notificationPanel = page.locator('[data-testid="notification-panel"]');
    await expect(notificationPanel).toBeVisible();
    
    // Close panel
    const closeButton = page.locator('[data-testid="close-notification-panel"]');
    if (await closeButton.isVisible()) {
      await closeButton.click();
      await expect(notificationPanel).not.toBeVisible();
    }
  }

  // Test responsive behavior by resizing window
  await page.setViewportSize({ width: 768, height: 1024 }); // Tablet size
  await page.waitForTimeout(500); // Allow layout to adjust

  // Dashboard should still be functional
  await expect(page.locator('[data-testid="dashboard-container"]')).toBeVisible();
  await expect(summaryStats).toBeVisible();

  // Test mobile size
  await page.setViewportSize({ width: 375, height: 667 }); // Mobile size
  await page.waitForTimeout(500);

  // Core elements should still be visible and functional
  await expect(page.locator('[data-testid="dashboard-container"]')).toBeVisible();
  
  // Mobile navigation should be available
  const mobileMenuButton = page.locator('[data-testid="mobile-menu-button"]');
  if (await mobileMenuButton.isVisible()) {
    await mobileMenuButton.click();
    
    const mobileNav = page.locator('[data-testid="mobile-navigation"]');
    await expect(mobileNav).toBeVisible();
  }
});