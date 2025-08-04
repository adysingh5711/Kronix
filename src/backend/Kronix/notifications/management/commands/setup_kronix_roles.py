"""Management command to set up Kronix LIMS roles and permissions."""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group
from notifications.permissions import setup_kronix_groups, assign_user_to_group


class Command(BaseCommand):
    """Management command to set up Kronix LIMS roles and permissions."""

    help = "Set up Kronix LIMS user roles and permissions"

    def add_arguments(self, parser):
        """Add command arguments."""
        parser.add_argument(
            "--create-demo-users",
            action="store_true",
            help="Create demo users for testing",
        )

        parser.add_argument(
            "--assign-existing-users",
            action="store_true",
            help="Assign existing users to default roles",
        )

    def handle(self, *args, **options):
        """Handle the command execution."""
        self.stdout.write(
            self.style.SUCCESS("Setting up Kronix LIMS roles and permissions...")
        )

        # Set up the groups and permissions
        admin_group, user_group = setup_kronix_groups()

        self.stdout.write(
            self.style.SUCCESS(
                f"Created/updated groups: {admin_group.name}, {user_group.name}"
            )
        )

        # Create demo users if requested
        if options["create_demo_users"]:
            self.create_demo_users(admin_group, user_group)

        # Assign existing users if requested
        if options["assign_existing_users"]:
            self.assign_existing_users()

        self.stdout.write(
            self.style.SUCCESS("Kronix LIMS roles and permissions setup complete!")
        )

    def create_demo_users(self, admin_group, user_group):
        """Create demo users for testing."""
        # Create demo admin user
        admin_user, created = User.objects.get_or_create(
            username="KRONIX_admin",
            defaults={
                "email": "admin@kronix.local",
                "first_name": "Kronix",
                "last_name": "Administrator",
                "is_staff": True,
            },
        )

        if created:
            admin_user.set_password("admin123")
            admin_user.save()
            self.stdout.write(
                self.style.SUCCESS(f"Created demo admin user: {admin_user.username}")
            )

        assign_user_to_group(admin_user, "Admin")

        # Create demo regular user
        regular_user, created = User.objects.get_or_create(
            username="KRONIX_user",
            defaults={
                "email": "user@kronix.local",
                "first_name": "Kronix",
                "last_name": "User",
            },
        )

        if created:
            regular_user.set_password("user123")
            regular_user.save()
            self.stdout.write(
                self.style.SUCCESS(
                    f"Created demo regular user: {regular_user.username}"
                )
            )

        assign_user_to_group(regular_user, "User")

        self.stdout.write(
            self.style.WARNING("Demo users created with default passwords:")
        )
        self.stdout.write(f"  Admin: KRONIX_admin / admin123")
        self.stdout.write(f"  User:  KRONIX_user / user123")
        self.stdout.write(
            self.style.WARNING("Please change these passwords in production!")
        )

    def assign_existing_users(self):
        """Assign existing users to default roles."""
        # Assign all staff users to Admin group
        staff_users = User.objects.filter(is_staff=True)
        admin_count = 0

        for user in staff_users:
            if not user.groups.filter(name__in=["Admin", "User"]).exists():
                assign_user_to_group(user, "Admin")
                admin_count += 1

        # Assign all non-staff users to User group
        regular_users = User.objects.filter(is_staff=False, is_superuser=False)
        user_count = 0

        for user in regular_users:
            if not user.groups.filter(name__in=["Admin", "User"]).exists():
                assign_user_to_group(user, "User")
                user_count += 1

        self.stdout.write(
            self.style.SUCCESS(f"Assigned {admin_count} staff users to Admin group")
        )
        self.stdout.write(
            self.style.SUCCESS(f"Assigned {user_count} regular users to User group")
        )

    def display_current_setup(self):
        """Display current role setup."""
        admin_group = Group.objects.filter(name="Admin").first()
        user_group = Group.objects.filter(name="User").first()

        if admin_group:
            admin_users = admin_group.user_set.all()
            self.stdout.write(f"Admin users ({admin_users.count()}):")
            for user in admin_users:
                self.stdout.write(f"  - {user.username} ({user.email})")

        if user_group:
            regular_users = user_group.user_set.all()
            self.stdout.write(f"Regular users ({regular_users.count()}):")
            for user in regular_users:
                self.stdout.write(f"  - {user.username} ({user.email})")
