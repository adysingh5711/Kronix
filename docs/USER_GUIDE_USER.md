# Kronix LIMS - User Guide

This guide covers all functions available to regular Users in Kronix LIMS for daily inventory operations.

## 🔑 User Access

Regular users have access to:

- View and search inventory
- Perform stock movements (inward/outward)
- View transaction history
- Access dashboard analytics
- Manage personal notifications

**Login**: Use your user credentials (default test: `user` / `user123`)

## 🏠 Dashboard Overview

### Main Dashboard Features

**Monthly Analytics**:

- **Inward Movements**: Components added to inventory
- **Outward Movements**: Components removed from inventory
- **Interactive Charts**: Click and hover for details
- **Trend Analysis**: Compare current vs previous months

**Current Status Panels**:

- **Low Stock Items**: Components below critical thresholds
- **Old Stock Items**: Components with no movement in 3+ months
- **Recent Transactions**: Your latest stock movements

**Notification Center**:

- **Unread Alerts**: New notifications requiring attention
- **Alert Types**: Low stock and old inventory warnings
- **Quick Actions**: Mark as read, view details

### Mobile Dashboard

**Responsive Design**:

- Adapts to phone and tablet screens
- Touch-friendly interface
- Swipe gestures for navigation
- Optimized for one-handed use

## 📦 Inventory Management

### Viewing Components

**Browse All Parts**:

1. Navigate to "Parts" → "View Parts"
2. Use search bar to find specific components
3. Filter by category, status, or stock level
4. Click on any part for detailed information

**Part Details Include**:

- **Basic Info**: Name, description, category
- **Stock Levels**: Current quantity, location
- **Custom Fields**:
  - Datasheet Link (click to open)
  - Critical Low Threshold
  - Last Outward Date
- **Transaction History**: Recent movements

**Search and Filters**:

- **Text Search**: Search by name, description, or part number
- **Category Filter**: Filter by component type
- **Stock Status**: Show only low stock or out of stock items
- **Advanced Filters**: Date ranges, locations, users

### Stock Locations

**View Storage Locations**:

1. Go to "Stock" → "Stock Locations"
2. Browse hierarchical location structure
3. Click on location to see contents
4. Use breadcrumb navigation

**Location Information**:

- **Hierarchy**: Main → Sub-locations
- **Contents**: All stock items in location
- **Capacity**: Available space information
- **Access**: Location-specific permissions

## 📥📤 Stock Movements

### Inward Movements (Adding Stock)

**Add Components to Inventory**:

1. Navigate to "Stock" → "Stock Items"
2. Find the component you want to add stock to
3. Click "Add Stock" button
4. Fill in the form:
   - **Quantity**: Amount to add
   - **Location**: Where to store (if different)
   - **Reason/Project**: Why adding stock (optional)
   - **Notes**: Additional details (optional)
5. Click "Add Stock" to confirm

**Bulk Inward Movements**:

1. Select multiple stock items using checkboxes
2. Choose "Add Stock" from bulk actions
3. Enter quantity for each selected item
4. Apply changes to all selected items

### Outward Movements (Removing Stock)

**Remove Components from Inventory**:

1. Navigate to "Stock" → "Stock Items"
2. Find the component you want to remove stock from
3. Click "Remove Stock" button
4. Fill in the form:
   - **Quantity**: Amount to remove
   - **Reason/Project**: Purpose of removal (recommended)
   - **Notes**: Additional context (optional)
5. Click "Remove Stock" to confirm

**Important Notes**:

- Cannot remove more stock than available
- System automatically updates "Last Outward Date"
- Transaction is logged for audit trail
- Low stock alerts may be triggered

### Mobile Stock Movements

**Touch-Optimized Interface**:

- Large buttons for easy tapping
- Simplified forms for quick entry
- Barcode scanning (if camera available)
- Voice input for notes (device dependent)

**Quick Actions**:

- Swipe gestures for common operations
- One-tap quantity adjustments
- Recent items for faster access
- Offline capability for basic operations

## 📊 Transaction History

### Viewing Your Transactions

**Personal Transaction Log**:

1. Go to "Stock" → "My Transactions"
2. View all your stock movements
3. Filter by date range or part
4. Export data if needed

**Transaction Details**:

- **Date/Time**: When movement occurred
- **Part**: Component involved
- **Type**: Inward or Outward
- **Quantity**: Amount moved
- **Reason**: Purpose of movement
- **Notes**: Additional context

### System-Wide Transactions

**View All Movements** (if permitted):

1. Navigate to "Stock" → "All Transactions"
2. See movements by all users
3. Filter by user, part, or date
4. Analyze usage patterns

## 🔔 Notifications

### Managing Alerts

**View Notifications**:

1. Click notification icon in top navigation
2. See list of unread alerts
3. Click on notification for details
4. Mark as read when addressed

**Notification Types**:

- **Low Stock**: Components below critical threshold
- **Old Stock**: Items with no recent movement
- **System**: Important system messages

**Notification Actions**:

- **Mark as Read**: Acknowledge notification
- **View Part**: Go directly to component details
- **Take Action**: Perform suggested action (reorder, move stock)

### Mobile Notifications

**Push Notifications** (if enabled):

- Receive alerts on mobile device
- Quick actions from notification
- Badge counts on app icon
- Sound and vibration alerts

## 🔍 Search and Discovery

### Finding Components

**Quick Search**:

- Use search bar in top navigation
- Search by name, description, or part number
- Results show stock levels and locations
- Click result to view details

**Advanced Search**:

1. Go to "Parts" → "Advanced Search"
2. Use multiple criteria:
   - Category
   - Stock level range
   - Date ranges
   - Custom field values
3. Save frequent searches
4. Export search results

**Barcode Scanning** (mobile):

- Use camera to scan component barcodes
- Instantly view component details
- Quick access to stock operations
- Works offline with cached data

## 📱 Mobile Features

### Mobile-Specific Functions

**Optimized Workflows**:

- **Quick Stock Check**: Scan or search for instant stock levels
- **Fast Movements**: Streamlined inward/outward operations
- **Location Finder**: GPS integration for location mapping
- **Offline Mode**: Basic functions work without internet

**Touch Interface**:

- **Swipe Navigation**: Swipe between screens
- **Pull to Refresh**: Update data with pull gesture
- **Long Press**: Access context menus
- **Pinch to Zoom**: Zoom charts and images

### Mobile Best Practices

**Efficient Usage**:

1. **Bookmark Frequently Used Parts**: Quick access to common components
2. **Use Voice Input**: Speak notes instead of typing
3. **Batch Operations**: Group similar movements together
4. **Sync Regularly**: Ensure data is up to date

## 🛠️ Personal Settings

### Account Management

**Update Profile**:

1. Click your username (top right)
2. Select "Profile Settings"
3. Update personal information:
   - Name and contact details
   - Email preferences
   - Language and timezone
   - Notification settings

**Change Password**:

1. Go to Profile Settings
2. Click "Change Password"
3. Enter current password
4. Enter new password twice
5. Save changes

### Preferences

**Customize Interface**:

- **Theme**: Light or dark mode
- **Language**: Select preferred language
- **Date Format**: Choose date display format
- **Number Format**: Decimal and thousand separators

**Notification Preferences**:

- **Email Alerts**: Enable/disable email notifications
- **Push Notifications**: Mobile app notification settings
- **Alert Types**: Choose which alerts to receive
- **Frequency**: How often to receive digest emails

## 🚨 Troubleshooting

### Common Issues

**Cannot Find Component**:

1. Check spelling in search
2. Try searching by part number
3. Browse by category
4. Contact admin if component should exist

**Stock Movement Failed**:

1. Verify sufficient stock for outward movements
2. Check you have permission for the operation
3. Ensure all required fields are filled
4. Try refreshing the page

**Mobile App Issues**:

1. Check internet connection
2. Update app to latest version
3. Clear app cache
4. Restart app

### Getting Help

**Self-Service Options**:

- **Help Documentation**: Built-in help system
- **Video Tutorials**: Step-by-step guides
- **FAQ**: Common questions and answers
- **Search**: Find specific topics

**Contact Support**:

- **Admin Users**: Contact your system administrator
- **Help Desk**: Submit support ticket
- **Community**: User forums and discussions

## 💡 Tips and Best Practices

### Efficient Inventory Management

**Daily Practices**:

1. **Check Dashboard**: Review alerts and metrics daily
2. **Update Stock Promptly**: Record movements immediately
3. **Use Descriptive Notes**: Add context to transactions
4. **Monitor Low Stock**: Address alerts promptly

**Organization Tips**:

1. **Consistent Naming**: Use standard naming conventions
2. **Proper Categorization**: Keep components well-organized
3. **Regular Audits**: Verify physical vs system stock
4. **Documentation**: Keep datasheets and specs updated

### Mobile Efficiency

**Quick Operations**:

1. **Favorites**: Bookmark frequently used components
2. **Recent Items**: Access recently viewed parts quickly
3. **Batch Processing**: Group similar operations
4. **Voice Commands**: Use voice input when available

---

_This guide covers the essential user functions. For advanced features or administrative tasks, contact your system administrator or refer to the Admin User Guide._
