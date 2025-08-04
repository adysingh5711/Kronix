# Kronix LIMS Feature Configuration

This document describes the feature configuration system implemented for the Kronix LIMS customization project.

## Overview

The feature configuration system provides role-based visibility control to hide or disable non-essential Kronix features for different user roles. This creates a simplified interface for regular users while maintaining full functionality for administrators.

## User Roles

### Admin Users (Staff/Superuser)

- Have access to all Kronix features
- Can see all navigation tabs and panels
- Can manage users and system settings
- Have full access to BOM management, purchasing, sales, and manufacturing features

### Regular Users (User Role)

- Have simplified interface with only essential features
- Limited navigation tabs (Dashboard, LIMS Dashboard, Parts, Stock)
- Hidden complex features like BOM management, purchasing workflows, and supplier management
- Cannot access user management or system settings

## Hidden Features for User Role

### Navigation Tabs

- Manufacturing (Build Orders)
- Purchasing (Purchase Orders, Suppliers)
- Sales (Sales Orders, Customers)

### Part Management Features

- Bill of Materials (BOM) management
- Supplier part management
- Manufacturer part management
- Part variants
- Part allocations
- Part pricing
- Related parts
- Test templates

### Stock Management Features

- Stock allocations (build/sales orders)
- Test data management
- Installed items tracking
- Child items hierarchy

### Administrative Features

- User management
- System settings
- Plugin management

## Implementation

### Backend Configuration

The feature configuration is implemented in `src/backend/Kronix/kronix/feature_config.py`:

```python
class FeatureConfig:
    """Configuration class for managing feature visibility based on user roles."""

    HIDDEN_FEATURES_FOR_USER_ROLE = {
        'navigation_tabs': ['manufacturing', 'purchasing', 'sales'],
        'part_features': ['bom_management', 'supplier_parts', 'manufacturer_parts'],
        'stock_features': ['build_orders', 'stock_ownership', 'advanced_tracking'],
        'admin_features': ['user_management', 'system_settings', 'plugin_management']
    }
```

### API Endpoint

A REST API endpoint is available at `/api/user/features/` to retrieve feature configuration for the current user:

```json
{
  "navigation": [...],
  "simplified_interfaces": {
    "part": true,
    "stock": true,
    "dashboard": true
  },
  "hidden_features": {...},
  "is_admin": false
}
```

### Frontend Implementation

The frontend automatically adapts based on user role:

1. **Navigation Links** (`src/frontend/src/defaults/links.tsx`):

   - Shows simplified navigation for User role
   - Hides manufacturing, purchasing, and sales tabs

2. **Part Detail Page** (`src/frontend/src/pages/part/PartDetail.tsx`):

   - Hides BOM, pricing, suppliers, and other complex panels for User role
   - Maintains core functionality (details, parameters, stock)

3. **Stock Detail Page** (`src/frontend/src/pages/stock/StockDetail.tsx`):
   - Hides allocations, test data, and advanced tracking for User role
   - Keeps essential stock information and tracking

## Configuration Management

### Enabling/Disabling Features

Features are automatically configured based on user role. No manual configuration is required.

### Adding New Feature Controls

To add new feature controls:

1. Update `HIDDEN_FEATURES_FOR_USER_ROLE` in `feature_config.py`
2. Add corresponding checks in frontend components
3. Use `isAdmin = user.isStaff() || user.isSuperuser()` pattern

### Testing Feature Visibility

1. Create test users with different roles
2. Log in as each user type
3. Verify appropriate features are visible/hidden
4. Test functionality remains intact for visible features

## Benefits

1. **Simplified User Experience**: Regular users see only relevant features
2. **Reduced Complexity**: Eliminates confusion from unused advanced features
3. **Role-Based Security**: Prevents access to administrative functions
4. **Maintainable**: Centralized configuration system
5. **Flexible**: Easy to modify feature visibility as requirements change

## Future Enhancements

1. **Granular Permissions**: More fine-grained control over individual features
2. **Custom Roles**: Support for custom user roles beyond Admin/User
3. **Dynamic Configuration**: Runtime configuration changes without code updates
4. **Feature Toggles**: Per-installation feature enabling/disabling
