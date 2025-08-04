# Kronix LIMS UI Integration

This document describes how the custom LIMS components are integrated with the existing Kronix UI.

## Integration Overview

The custom LIMS functionality has been seamlessly integrated into the existing Kronix interface while maintaining visual consistency and user experience standards.

## Navigation Integration

### Main Navigation Tabs

The custom LIMS components are accessible through the main navigation:

1. **LIMS Dashboard** (`/kronix-dashboard`)

   - Added as a new tab in the main navigation
   - Visible to all authenticated users
   - Provides comprehensive inventory analytics

2. **Stock Movement** (`/stock/movement`)
   - Integrated under the Stock section
   - Mobile-optimized interface for inventory transactions
   - Accessible from stock-related pages

### Breadcrumb Navigation

All custom pages include proper breadcrumb navigation:

```typescript
// LIMS Dashboard breadcrumbs
const breadcrumbs = [
  { name: t`Home`, url: "/" },
  { name: t`LIMS Dashboard`, url: "/kronix-dashboard" },
];

// Stock Movement breadcrumbs
const breadcrumbs = [
  { name: t`Home`, url: "/" },
  { name: t`Stock`, url: "/stock" },
  { name: t`Stock Movement`, url: "/stock/movement" },
];
```

## Visual Consistency

### Mantine UI Theme Integration

All custom components use the existing Mantine UI theme:

```typescript
import { useMantineTheme } from "@mantine/core";

export function CustomComponent() {
  const theme = useMantineTheme();
  // Component uses theme colors, spacing, and typography
}
```

### Component Standards

- **Cards**: Use `Card` component with consistent `withBorder` and `shadow="sm"` props
- **Typography**: Follow existing text sizing and weight conventions
- **Colors**: Use theme-based colors for consistency
- **Spacing**: Use Mantine's spacing system (`gap`, `p`, `m` props)
- **Icons**: Use Tabler icons consistent with existing interface

### Layout Patterns

Custom components follow established Kronix layout patterns:

1. **Page Structure**:

   ```typescript
   <Stack gap="md">
       <PageDetail title="..." subtitle="..." breadcrumbs={...} actions={...} />
       <Boundary label="...">
           {/* Page content */}
       </Boundary>
   </Stack>
   ```

2. **Grid Layouts**:
   ```typescript
   <Grid gutter="md">
     <Grid.Col span={{ base: 12, md: 6 }}>
       {/* Responsive grid items */}
     </Grid.Col>
   </Grid>
   ```

## Authentication Integration

### Session Management

Custom pages are protected by the existing authentication system:

- All routes are wrapped in `ProtectedRoute` component
- Authentication state is managed by existing `useUserState` hook
- No additional authentication logic required

### Permission Handling

Role-based access control is integrated with existing permission system:

```typescript
// Check user role for feature visibility
const isAdmin = user.isStaff() || user.isSuperuser();

// Hide features based on role
hidden: !isAdmin || !user.hasViewRole(UserRoles.stock);
```

## API Integration

### Endpoint Structure

Custom API endpoints follow Kronix conventions:

- **Dashboard Metrics**: `/api/notifications/dashboard/metrics/`
- **Stock Transactions**: `/api/stock/transaction/`
- **Notifications**: `/api/notifications/`

### Data Fetching

Uses existing API infrastructure:

```typescript
import { useApi } from "../contexts/ApiContext";
import { useQuery } from "@tanstack/react-query";

const api = useApi();
const query = useQuery({
  queryKey: ["dashboard-metrics"],
  queryFn: () => api.get("/api/notifications/dashboard/metrics/"),
});
```

## Mobile Responsiveness

### Responsive Design

All custom components are mobile-responsive:

1. **Breakpoint Usage**:

   ```typescript
   const isMobile = useMediaQuery("(max-width: 768px)");
   const isTablet = useMediaQuery("(min-width: 769px) and (max-width: 1024px)");
   ```

2. **Adaptive Layouts**:

   ```typescript
   <Grid.Col span={{ base: 12, md: 6, lg: 4 }}>
   ```

3. **Touch Optimization**:
   - Larger touch targets on mobile
   - Swipe gestures where appropriate
   - Mobile-specific input components

### Mobile-Specific Features

- **Mobile Settings Drawer**: Customizable mobile interface options
- **Compact Mode**: Reduced spacing for smaller screens
- **Touch-Optimized Forms**: Larger inputs and buttons
- **Mobile Navigation**: Simplified navigation patterns

## Component Architecture

### Widget System

Dashboard widgets follow a consistent pattern:

```typescript
interface WidgetProps {
  data?: DataType;
  loading: boolean;
  error: boolean;
  height?: number;
}

export function Widget({ data, loading, error, height }: WidgetProps) {
  if (loading) return <Loader />;
  if (error) return <Alert>Error message</Alert>;
  return <div>{/* Widget content */}</div>;
}
```

### Form Integration

Custom forms integrate with existing form patterns:

- Use Mantine's `useForm` hook
- Follow validation patterns
- Integrate with notification system
- Support mobile optimization

## Error Handling

### Consistent Error States

All components handle errors consistently:

```typescript
if (error) {
  return (
    <Alert icon={<IconAlertCircle />} color="red">
      {t`Failed to load data. Please try again.`}
    </Alert>
  );
}
```

### Loading States

Consistent loading indicators:

```typescript
if (loading) {
  return (
    <Center>
      <Loader />
    </Center>
  );
}
```

## Testing Integration

### Component Testing

Custom components include tests that verify:

- Proper rendering with mock data
- Error state handling
- Loading state display
- User interaction handling
- Mobile responsiveness

### API Testing

Backend integration includes:

- API endpoint tests
- Permission verification
- Data validation
- Error handling

## Performance Considerations

### Query Optimization

- Use React Query for caching
- Implement proper refetch intervals
- Optimize database queries
- Use pagination where appropriate

### Bundle Size

- Lazy load components where possible
- Use tree shaking for unused code
- Optimize image assets
- Minimize bundle size impact

## Accessibility

### ARIA Labels

All interactive elements include proper ARIA labels:

```typescript
<ActionIcon aria-label="Refresh dashboard">
  <IconRefresh />
</ActionIcon>
```

### Keyboard Navigation

- All interactive elements are keyboard accessible
- Proper tab order maintained
- Keyboard shortcuts where appropriate

### Screen Reader Support

- Semantic HTML structure
- Proper heading hierarchy
- Descriptive text for complex widgets

## Future Enhancements

### Planned Improvements

1. **Enhanced Mobile Experience**:

   - Progressive Web App features
   - Offline capability
   - Push notifications

2. **Advanced Analytics**:

   - More chart types
   - Custom date ranges
   - Export functionality

3. **Customization**:
   - User-configurable dashboards
   - Custom widget arrangements
   - Personalized settings

### Extensibility

The integration is designed to be extensible:

- Plugin-friendly architecture
- Configurable components
- Modular design patterns
- Clear separation of concerns
