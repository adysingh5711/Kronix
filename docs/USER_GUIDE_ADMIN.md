# Kronix LIMS - Admin User Guide

This guide covers all administrative functions available to Admin users in Kronix LIMS.

## 🔑 Admin Access

Admin users have full system access including:

- User management and role assignment
- System configuration and thresholds
- All inventory operations
- Advanced reporting and analytics
- Database administration

**Login**: Use your admin credentials (default: `admin` / `admin123`)

## 👥 User Management

### Creating New Users

1. **Navigate to Admin Panel**:

   - Click on your username (top right)
   - Select "Admin Interface" or go to `/admin/`

2. **Add New User**:

   - Go to "Authentication and Authorization" → "Users"
   - Click "Add User" button
   - Fill in required fields:
     - Username (unique identifier)
     - Password (minimum 8 characters)
     - Email address

3. **Set User Permissions**:

   - **Staff Status**: Check to allow admin interface access
   - **Superuser Status**: Check for full admin privileges (use sparingly)
   - **Groups**: Assign to "Users" group for limited access

4. **Configure Profile**:
   - First Name and Last Name
   - Email notifications preferences
   - Language and timezone settings

### Managing Existing Users

**Edit User Details**:

1. Go to Admin → Users
2. Click on username to edit
3. Modify permissions, groups, or personal information
4. Save changes

**Reset User Password**:

1. Edit user in admin interface
2. Click "this form" link next to password field
3. Enter new password twice
4. Save changes

**Deactivate User**:

1. Edit user in admin interface
2. Uncheck "Active" status
3. User will be unable to login but data is preserved

## 🔧 System Configuration

### Component Threshold Management

**Set Critical Low Thresholds**:

1. Navigate to Parts → View Parts
2. Click on any part to edit
3. Update "Critical Low Threshold" field
4. Save changes
5. System will automatically generate alerts when stock falls below this level

**Bulk Threshold Updates**:

1. Go to Admin Interface → Parts
2. Select multiple parts using checkboxes
3. Choose "Update critical thresholds" from Actions dropdown
4. Set new threshold value
5. Apply to selected parts

### Notification Settings

**Configure Alert Frequency**:

1. Admin Interface → Periodic Tasks
2. Find "check_low_stock_alerts" task
3. Modify interval (default: hourly)
4. Find "check_old_stock_alerts" task
5. Modify interval (default: daily)

**Email Notifications** (if configured):

1. Admin Interface → Email Settings
2. Configure SMTP settings
3. Test email delivery
4. Enable notifications for specific alert types

## 📊 Advanced Analytics

### Dashboard Management

**View System Metrics**:

- Monthly transaction volumes
- Stock level trends
- User activity reports
- System performance metrics

**Export Data**:

1. Navigate to desired data view
2. Use "Export" functionality
3. Choose format (CSV, Excel, PDF)
4. Download for external analysis

### Custom Reports

**Stock Movement Reports**:

1. Go to Stock → Transactions
2. Apply date range filters
3. Filter by user, part, or movement type
4. Export filtered results

**Low Stock Analysis**:

1. Dashboard → Low Stock Items
2. Review components below threshold
3. Analyze trends and patterns
4. Plan procurement accordingly

## 🔔 Notification Management

### System Alerts

**Review All Notifications**:

1. Dashboard → Notifications Panel
2. View unread alerts
3. Click to view details
4. Mark as read when addressed

**Alert Types**:

- **Low Stock**: Components below critical threshold
- **Old Stock**: Items with no movement in 3+ months
- **System**: Database or application issues

### Bulk Operations

**Mark Multiple Notifications**:

1. Admin Interface → Notification Alerts
2. Select multiple notifications
3. Choose "Mark as read" action
4. Apply to selected items

## 🛠️ System Maintenance

### Database Management

**Backup Database**:

```bash
# Create backup
docker-compose -f docker-compose.dev.yml exec db pg_dump -U pguser kronix > backup_$(date +%Y%m%d).sql

# Verify backup
ls -la backup_*.sql
```

**Monitor Database Size**:

1. Admin Interface → Database Info
2. Review table sizes
3. Check for growth trends
4. Plan maintenance windows

### Performance Monitoring

**System Health Checks**:

1. Admin Interface → System Status
2. Review service status
3. Check memory and CPU usage
4. Monitor response times

**Log Analysis**:

```bash
# View application logs
docker-compose -f docker-compose.dev.yml logs -f web

# Check for errors
docker-compose -f docker-compose.dev.yml logs web | grep ERROR
```

## 📱 Mobile Administration

### Mobile-Optimized Admin Tasks

**Quick Actions on Mobile**:

- User password resets
- Threshold adjustments
- Notification management
- Emergency system access

**Mobile Dashboard**:

- Responsive design adapts to screen size
- Touch-friendly controls
- Essential metrics visible
- Quick access to critical functions

## 🔒 Security Management

### Access Control

**Review User Permissions**:

1. Regularly audit user accounts
2. Remove inactive users
3. Update permissions as roles change
4. Monitor login activity

**Security Best Practices**:

- Enforce strong passwords
- Regular permission reviews
- Monitor failed login attempts
- Keep system updated

### Audit Trail

**Track System Changes**:

1. Admin Interface → Log Entries
2. Review user actions
3. Monitor data modifications
4. Investigate suspicious activity

## 🚨 Troubleshooting

### Common Admin Issues

**User Cannot Login**:

1. Check user is active
2. Verify password hasn't expired
3. Confirm group permissions
4. Check for account lockouts

**Notifications Not Working**:

1. Verify background tasks are running
2. Check notification settings
3. Test email configuration
4. Review task logs

**Performance Issues**:

1. Monitor database queries
2. Check memory usage
3. Review background task queue
4. Analyze slow operations

### Emergency Procedures

**System Recovery**:

1. Access via admin interface
2. Check service status
3. Restart services if needed
4. Restore from backup if necessary

**Data Recovery**:

```bash
# Restore from backup
docker-compose -f docker-compose.dev.yml exec -T db psql -U pguser kronix < backup_file.sql
```

## 📞 Support and Resources

### Getting Help

- **System Logs**: Check application logs for errors
- **Documentation**: Refer to technical documentation
- **Community**: Kronix community forums
- **Professional Support**: Contact system administrators

### Best Practices

1. **Regular Backups**: Schedule automated backups
2. **User Training**: Provide training for new users
3. **System Updates**: Keep system components updated
4. **Security Reviews**: Regular security assessments
5. **Performance Monitoring**: Continuous system monitoring

---

_This guide covers the essential administrative functions. For advanced configuration or custom development, refer to the technical documentation or contact your system administrator._
