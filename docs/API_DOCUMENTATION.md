# Kronix LIMS - API Documentation

This document describes the custom API endpoints added to Kronix for Kronix LIMS functionality.

## 🔗 Base URL

All API endpoints are relative to the base URL:

```
http://localhost:8000/api/
```

## 🔐 Authentication

All API endpoints require authentication. Use one of the following methods:

### Token Authentication

```bash
curl -H "Authorization: Token YOUR_TOKEN_HERE" http://localhost:8000/api/endpoint/
```

### Session Authentication

Login via the web interface, then use session cookies for API requests.

### Basic Authentication

```bash
curl -u username:password http://localhost:8000/api/endpoint/
```

## 📊 Dashboard API Endpoints

### Get Dashboard Metrics

**Endpoint**: `GET /api/dashboard/metrics/`

**Description**: Returns comprehensive dashboard analytics data including monthly trends, current stock status, and alerts.

**Response Format**:

```json
{
  "monthly_inward": [
    {
      "month": "2024-01",
      "count": 45,
      "total_quantity": 1250
    },
    {
      "month": "2024-02",
      "count": 52,
      "total_quantity": 1380
    }
  ],
  "monthly_outward": [
    {
      "month": "2024-01",
      "count": 38,
      "total_quantity": 890
    },
    {
      "month": "2024-02",
      "count": 41,
      "total_quantity": 920
    }
  ],
  "low_stock_items": [
    {
      "id": 1,
      "name": "Resistor 10K Ohm",
      "current_quantity": 15,
      "critical_threshold": 50,
      "datasheet_link": "https://example.com/datasheet.pdf"
    }
  ],
  "old_stock_items": [
    {
      "id": 2,
      "name": "Capacitor 100uF",
      "last_outward_date": "2023-10-15T10:30:00Z",
      "days_since_movement": 95
    }
  ]
}
```

**Example Request**:

```bash
curl -H "Authorization: Token YOUR_TOKEN" \
     http://localhost:8000/api/dashboard/metrics/
```

**Error Responses**:

- `401 Unauthorized`: Invalid or missing authentication
- `403 Forbidden`: Insufficient permissions
- `500 Internal Server Error`: Server error

## 🔔 Notification API Endpoints

### List Notifications

**Endpoint**: `GET /api/notifications/`

**Description**: Returns list of notifications for the authenticated user.

**Query Parameters**:

- `is_read` (boolean): Filter by read status (default: false for unread only)
- `alert_type` (string): Filter by alert type (`low_stock`, `old_stock`)
- `limit` (integer): Number of results per page (default: 20)
- `offset` (integer): Pagination offset

**Response Format**:

```json
{
  "count": 5,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "part": {
        "id": 1,
        "name": "Resistor 10K Ohm",
        "current_quantity": 15
      },
      "alert_type": "low_stock",
      "message": "Stock for Resistor 10K Ohm is below threshold (15 < 50)",
      "created_date": "2024-02-15T14:30:00Z",
      "is_read": false
    }
  ]
}
```

**Example Request**:

```bash
# Get unread notifications
curl -H "Authorization: Token YOUR_TOKEN" \
     http://localhost:8000/api/notifications/

# Get all notifications (read and unread)
curl -H "Authorization: Token YOUR_TOKEN" \
     "http://localhost:8000/api/notifications/?is_read="

# Get only low stock alerts
curl -H "Authorization: Token YOUR_TOKEN" \
     "http://localhost:8000/api/notifications/?alert_type=low_stock"
```

### Mark Notification as Read

**Endpoint**: `POST /api/notifications/{id}/mark_read/`

**Description**: Marks a specific notification as read.

**Response Format**:

```json
{
  "success": true,
  "message": "Notification marked as read"
}
```

**Example Request**:

```bash
curl -X POST \
     -H "Authorization: Token YOUR_TOKEN" \
     http://localhost:8000/api/notifications/1/mark_read/
```

### Bulk Mark Notifications as Read

**Endpoint**: `POST /api/notifications/mark_all_read/`

**Description**: Marks all unread notifications as read for the authenticated user.

**Request Body** (optional):

```json
{
  "alert_type": "low_stock" // Optional: only mark specific type as read
}
```

**Response Format**:

```json
{
  "success": true,
  "marked_count": 5,
  "message": "5 notifications marked as read"
}
```

**Example Request**:

```bash
# Mark all notifications as read
curl -X POST \
     -H "Authorization: Token YOUR_TOKEN" \
     -H "Content-Type: application/json" \
     http://localhost:8000/api/notifications/mark_all_read/

# Mark only low stock notifications as read
curl -X POST \
     -H "Authorization: Token YOUR_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"alert_type": "low_stock"}' \
     http://localhost:8000/api/notifications/mark_all_read/
```

## 📦 Stock Transaction API Endpoints

### List Stock Transactions

**Endpoint**: `GET /api/stock/transactions/`

**Description**: Returns detailed stock transaction history.

**Query Parameters**:

- `part` (integer): Filter by part ID
- `user` (integer): Filter by user ID
- `movement_type` (string): Filter by type (`Inward`, `Outward`)
- `date_after` (date): Transactions after this date (YYYY-MM-DD)
- `date_before` (date): Transactions before this date (YYYY-MM-DD)
- `limit` (integer): Results per page (default: 50)
- `offset` (integer): Pagination offset

**Response Format**:

```json
{
  "count": 150,
  "next": "http://localhost:8000/api/stock/transactions/?offset=50",
  "previous": null,
  "results": [
    {
      "id": 1,
      "part": {
        "id": 1,
        "name": "Resistor 10K Ohm",
        "IPN": "RES-10K-0.25W"
      },
      "user": {
        "id": 2,
        "username": "user",
        "first_name": "Test",
        "last_name": "User"
      },
      "movement_type": "Outward",
      "quantity_changed": 25,
      "transaction_date": "2024-02-15T10:30:00Z",
      "reason_project": "Project Alpha - Prototype Build",
      "notes": "Used for initial prototype testing"
    }
  ]
}
```

**Example Requests**:

```bash
# Get all transactions
curl -H "Authorization: Token YOUR_TOKEN" \
     http://localhost:8000/api/stock/transactions/

# Get transactions for specific part
curl -H "Authorization: Token YOUR_TOKEN" \
     "http://localhost:8000/api/stock/transactions/?part=1"

# Get outward movements in date range
curl -H "Authorization: Token YOUR_TOKEN" \
     "http://localhost:8000/api/stock/transactions/?movement_type=Outward&date_after=2024-02-01&date_before=2024-02-29"
```

### Create Stock Transaction

**Endpoint**: `POST /api/stock/transactions/`

**Description**: Creates a new stock transaction (used internally by stock movement operations).

**Request Body**:

```json
{
  "part": 1,
  "movement_type": "Outward",
  "quantity_changed": 10,
  "reason_project": "Project Beta",
  "notes": "Emergency allocation for testing"
}
```

**Response Format**:

```json
{
  "id": 151,
  "part": {
    "id": 1,
    "name": "Resistor 10K Ohm"
  },
  "user": {
    "id": 2,
    "username": "user"
  },
  "movement_type": "Outward",
  "quantity_changed": 10,
  "transaction_date": "2024-02-15T15:45:00Z",
  "reason_project": "Project Beta",
  "notes": "Emergency allocation for testing"
}
```

## 🔧 Extended Part API

### Part Model Extensions

The existing Part API endpoints now include additional fields:

**Additional Fields in Part Responses**:

```json
{
  "id": 1,
  "name": "Resistor 10K Ohm",
  "description": "10K Ohm 1/4W Carbon Film Resistor",
  // ... existing Kronix fields ...

  // Kronix LIMS custom fields
  "datasheet_link": "https://example.com/datasheets/resistor-10k.pdf",
  "critical_low_threshold": 50,
  "last_outward_date": "2024-02-10T14:20:00Z"
}
```

**Creating/Updating Parts**:
When creating or updating parts via the API, the custom fields are now required:

```bash
curl -X POST \
     -H "Authorization: Token YOUR_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{
       "name": "New Component",
       "description": "Test component",
       "category": 1,
       "datasheet_link": "https://example.com/datasheet.pdf",
       "critical_low_threshold": 25
     }' \
     http://localhost:8000/api/part/
```

## 📈 Analytics API Endpoints

### Monthly Transaction Summary

**Endpoint**: `GET /api/analytics/monthly-summary/`

**Description**: Returns monthly transaction summaries for analytics.

**Query Parameters**:

- `months` (integer): Number of months to include (default: 12)
- `year` (integer): Specific year to analyze

**Response Format**:

```json
{
  "summary": [
    {
      "month": "2024-01",
      "inward_count": 45,
      "inward_quantity": 1250,
      "outward_count": 38,
      "outward_quantity": 890,
      "net_change": 360,
      "unique_parts": 25
    }
  ],
  "totals": {
    "total_inward": 15680,
    "total_outward": 12340,
    "net_inventory_change": 3340
  }
}
```

### Part Usage Analytics

**Endpoint**: `GET /api/analytics/part-usage/`

**Description**: Returns usage analytics for parts.

**Query Parameters**:

- `days` (integer): Analysis period in days (default: 30)
- `limit` (integer): Number of parts to return (default: 20)

**Response Format**:

```json
{
  "most_used": [
    {
      "part": {
        "id": 1,
        "name": "Resistor 10K Ohm"
      },
      "total_outward": 150,
      "transaction_count": 12,
      "average_per_transaction": 12.5
    }
  ],
  "least_used": [
    {
      "part": {
        "id": 5,
        "name": "Specialty IC"
      },
      "total_outward": 2,
      "transaction_count": 1,
      "days_since_last_use": 45
    }
  ]
}
```

## 🔒 Permission Requirements

### Endpoint Permissions

| Endpoint                          | Admin Required | User Access            | Notes                              |
| --------------------------------- | -------------- | ---------------------- | ---------------------------------- |
| `/api/dashboard/metrics/`         | No             | Read-only              | All authenticated users            |
| `/api/notifications/`             | No             | Own notifications only | Users see only their notifications |
| `/api/stock/transactions/`        | No             | Read-only              | Users see all transactions         |
| `/api/analytics/monthly-summary/` | Yes            | No                     | Admin-only analytics               |
| `/api/analytics/part-usage/`      | Yes            | No                     | Admin-only analytics               |

### Role-Based Filtering

- **Admin Users**: Access to all data and endpoints
- **Regular Users**: Filtered data based on permissions
- **Anonymous Users**: No access to custom endpoints

## 🚨 Error Handling

### Common Error Responses

**400 Bad Request**:

```json
{
  "error": "Invalid request data",
  "details": {
    "critical_low_threshold": ["This field is required."]
  }
}
```

**401 Unauthorized**:

```json
{
  "detail": "Authentication credentials were not provided."
}
```

**403 Forbidden**:

```json
{
  "detail": "You do not have permission to perform this action."
}
```

**404 Not Found**:

```json
{
  "detail": "Not found."
}
```

**500 Internal Server Error**:

```json
{
  "error": "Internal server error",
  "message": "An unexpected error occurred. Please try again later."
}
```

## 📝 Rate Limiting

API endpoints are rate-limited to prevent abuse:

- **Dashboard endpoints**: 60 requests per minute
- **Notification endpoints**: 100 requests per minute
- **Transaction endpoints**: 200 requests per minute
- **Analytics endpoints**: 30 requests per minute (admin only)

Rate limit headers are included in responses:

```
X-RateLimit-Limit: 60
X-RateLimit-Remaining: 45
X-RateLimit-Reset: 1645123456
```

## 🔧 Development and Testing

### API Testing

**Using curl**:

```bash
# Get API token first
curl -X POST \
     -H "Content-Type: application/json" \
     -d '{"username": "admin", "password": "admin123"}' \
     http://localhost:8000/api/auth/login/

# Use token in subsequent requests
export TOKEN="your_token_here"
curl -H "Authorization: Token $TOKEN" \
     http://localhost:8000/api/dashboard/metrics/
```

**Using Python requests**:

```python
import requests

# Login and get token
response = requests.post('http://localhost:8000/api/auth/login/', {
    'username': 'admin',
    'password': 'admin123'
})
token = response.json()['token']

# Use token for API calls
headers = {'Authorization': f'Token {token}'}
response = requests.get('http://localhost:8000/api/dashboard/metrics/', headers=headers)
data = response.json()
```

### API Browser

Access the interactive API browser at:

```
http://localhost:8000/api/
```

This provides:

- Interactive endpoint testing
- Request/response examples
- Authentication testing
- Schema documentation

---

_This API documentation covers the custom endpoints added for Kronix LIMS. For standard Kronix API endpoints, refer to the main Kronix API documentation._
