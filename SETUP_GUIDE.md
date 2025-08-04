# Kronix LIMS - Setup Guide

## Prerequisites

- Docker and Docker Compose installed
- Git (for cloning if needed)
- At least 4GB RAM available for containers

## Development Environment Setup

### 1. Clone and Navigate (if not already done)

```bash
# If you haven't cloned the repository yet:
git clone https://github.com/Kronix/kronix.git
cd Kronix
```

### 2. Start Development Environment with Docker Compose

The project includes a development Docker Compose setup. Use the development configuration:

```bash
# Navigate to the container directory
cd contrib/container

# Start the development environment
docker-compose -f dev-docker-compose.yml up -d
```

This will start:

- PostgreSQL database (kronix-dev-db)
- Kronix development server (kronix-dev-server) on port 8000
- Background worker process (kronix-dev-worker)

### 3. Wait for Services to Initialize

Monitor the logs to ensure all services start properly:

```bash
docker-compose -f dev-docker-compose.yml logs -f
```

Wait for messages indicating:

- Database migrations completed
- Server started on port 8000
- Worker process ready

### 4. Create Superuser Account

Once the services are running, create an admin account:

```bash
# Execute command in the running server container
docker-compose -f dev-docker-compose.yml exec kronix-dev-server invoke superuser
```

Follow the prompts to create:

- **Username**: admin
- **Email**: admin@example.com
- **Password**: admin123

### 5. Access the Application

Open your browser and navigate to:

- **URL**: http://localhost:8000
- **Login**: admin / admin123

### 6. Import Sample Data

For testing and development, import sample component data:

1. Log into the admin interface
2. Navigate to Parts → Import Parts
3. Use the sample data or create test components with:
   - Name: "Test Component 1"
   - Description: "Sample electronic component"
   - Category: Create a "Electronics" category
   - Initial stock quantity: 100

## Development Workflow

### File Structure

```
Kronix/
├── src/backend/kronix/          # Django backend
│   ├── part/models.py              # Part model (to be extended)
│   ├── stock/models.py             # Stock models (to be extended)
│   └── manage.py                   # Django management
├── src/frontend/                   # React frontend
├── contrib/container/              # Docker configurations
└── .devcontainer/                  # VS Code dev container
```

### Making Changes

1. **Backend Changes**: Edit files in `src/backend/kronix/`

   - Django auto-reloads on file changes
   - Database migrations: `docker-compose exec kronix-dev-server invoke migrate`

2. **Frontend Changes**: Edit files in `src/frontend/src/`
   - React development server auto-reloads
   - Build frontend: `docker-compose exec kronix-dev-server invoke frontend-build`

### Database Access

Connect to PostgreSQL database:

```bash
docker-compose -f dev-docker-compose.yml exec kronix-dev-db psql -U pguser -d kronix
```

### Logs and Debugging

View application logs:

```bash
# All services
docker-compose -f dev-docker-compose.yml logs -f

# Specific service
docker-compose -f dev-docker-compose.yml logs -f kronix-dev-server
```

## Environment Variables

Key environment variables (in `contrib/container/docker.dev.env`):

- `KRONIX_DEBUG=True` - Enable debug mode
- `KRONIX_DB_ENGINE=postgresql` - Database engine
- `KRONIX_PLUGINS_ENABLED=True` - Enable plugin system
- `KRONIX_AUTO_UPDATE=True` - Auto-run migrations

## Troubleshooting

### Port Conflicts

If port 8000 is in use, modify `dev-docker-compose.yml`:

```yaml
ports:
  - "8001:8000" # Change external port
```

### Database Issues

Reset database:

```bash
docker-compose -f dev-docker-compose.yml down -v
docker-compose -f dev-docker-compose.yml up -d
```

### Permission Issues

Ensure Docker has proper permissions:

```bash
# Linux/Mac
sudo chown -R $USER:$USER .

# Windows (run as administrator)
icacls . /grant Everyone:F /T
```

## Next Steps

Once the environment is running:

1. Verify you can log in as admin
2. Create test parts and stock items
3. Explore the existing API at http://localhost:8000/api/
4. Begin implementing custom model extensions

## User Accounts for Testing

Create these accounts for role testing:

**Admin User** (already created):

- Username: admin
- Password: admin123
- Role: Superuser (full access)

**Regular User** (create via admin interface):

- Username: user
- Password: user123
- Role: Staff user with limited permissions

## Development Tools

- **Django Admin**: http://localhost:8000/admin/
- **API Browser**: http://localhost:8000/api/
- **Frontend**: http://localhost:8000/ (main application)
- **Database**: localhost:5432 (pguser/pgpassword/kronix)
