"""Unit tests for Kronix LIMS StockTransaction model."""

from django.test import TestCase
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import datetime, timedelta

from part.models import Part, PartCategory
from stock.models import StockTransaction


class KronixStockTransactionTest(TestCase):
    """Test cases for Kronix LIMS StockTransaction model."""

    def setUp(self):
        """Set up test data."""
        self.category = PartCategory.objects.create(
            name="Electronics", description="Electronic components"
        )

        self.part = Part.objects.create(
            name="Test Resistor",
            description="10K Ohm resistor for testing",
            category=self.category,
            datasheet_link="https://example.com/resistor.pdf",
            critical_low_threshold=50,
        )

        self.user = User.objects.create_user(
            username="testuser", email="test@example.com", password="testpass123"
        )

    def test_create_inward_transaction(self):
        """Test creating an inward stock transaction."""
        transaction = StockTransaction.objects.create(
            part=self.part,
            user=self.user,
            movement_type="Inward",
            quantity_changed=100,
            reason_project="Initial stock",
            notes="First delivery of resistors",
        )

        self.assertEqual(transaction.part, self.part)
        self.assertEqual(transaction.user, self.user)
        self.assertEqual(transaction.movement_type, "Inward")
        self.assertEqual(transaction.quantity_changed, 100)
        self.assertEqual(transaction.reason_project, "Initial stock")
        self.assertEqual(transaction.notes, "First delivery of resistors")
        self.assertTrue(transaction.is_inward)
        self.assertFalse(transaction.is_outward)

    def test_create_outward_transaction(self):
        """Test creating an outward stock transaction."""
        transaction = StockTransaction.objects.create(
            part=self.part,
            user=self.user,
            movement_type="Outward",
            quantity_changed=25,
            reason_project="Project Alpha",
            notes="Used in prototype build",
        )

        self.assertEqual(transaction.movement_type, "Outward")
        self.assertEqual(transaction.quantity_changed, 25)
        self.assertFalse(transaction.is_inward)
        self.assertTrue(transaction.is_outward)

    def test_transaction_without_user(self):
        """Test creating a transaction without a user (system transaction)."""
        transaction = StockTransaction.objects.create(
            part=self.part,
            user=None,  # System transaction
            movement_type="Inward",
            quantity_changed=50,
            reason_project="System adjustment",
            notes="Automated stock correction",
        )

        self.assertIsNone(transaction.user)
        self.assertEqual(transaction.reason_project, "System adjustment")

    def test_transaction_without_optional_fields(self):
        """Test creating a transaction with only required fields."""
        transaction = StockTransaction.objects.create(
            part=self.part,
            user=self.user,
            movement_type="Inward",
            quantity_changed=10,
            # reason_project and notes are optional
        )

        self.assertEqual(transaction.reason_project, "")
        self.assertEqual(transaction.notes, "")

    def test_invalid_movement_type(self):
        """Test that invalid movement types are rejected."""
        transaction = StockTransaction(
            part=self.part, user=self.user, movement_type="Invalid", quantity_changed=10
        )

        with self.assertRaises(ValidationError):
            transaction.full_clean()

    def test_zero_quantity_rejected(self):
        """Test that zero quantity is rejected."""
        transaction = StockTransaction(
            part=self.part, user=self.user, movement_type="Inward", quantity_changed=0
        )

        with self.assertRaises(ValidationError):
            transaction.full_clean()

    def test_negative_quantity_rejected(self):
        """Test that negative quantity is rejected."""
        transaction = StockTransaction(
            part=self.part, user=self.user, movement_type="Inward", quantity_changed=-5
        )

        with self.assertRaises(ValidationError):
            transaction.full_clean()

    def test_transaction_date_auto_populated(self):
        """Test that transaction_date is automatically populated."""
        before_creation = timezone.now()

        transaction = StockTransaction.objects.create(
            part=self.part, user=self.user, movement_type="Inward", quantity_changed=10
        )

        after_creation = timezone.now()

        self.assertIsNotNone(transaction.transaction_date)
        self.assertGreaterEqual(transaction.transaction_date, before_creation)
        self.assertLessEqual(transaction.transaction_date, after_creation)

    def test_outward_transaction_updates_part_last_outward_date(self):
        """Test that outward transactions update the part's last_outward_date."""
        # Ensure part starts with no last_outward_date
        self.assertIsNone(self.part.last_outward_date)

        before_transaction = timezone.now()

        # Create outward transaction
        transaction = StockTransaction.objects.create(
            part=self.part, user=self.user, movement_type="Outward", quantity_changed=5
        )

        after_transaction = timezone.now()

        # Refresh part from database
        self.part.refresh_from_db()

        # Check that last_outward_date was updated
        self.assertIsNotNone(self.part.last_outward_date)
        self.assertGreaterEqual(self.part.last_outward_date, before_transaction)
        self.assertLessEqual(self.part.last_outward_date, after_transaction)

    def test_inward_transaction_does_not_update_last_outward_date(self):
        """Test that inward transactions don't update last_outward_date."""
        # Set an initial last_outward_date
        initial_date = timezone.now() - timedelta(days=1)
        self.part.last_outward_date = initial_date
        self.part.save()

        # Create inward transaction
        StockTransaction.objects.create(
            part=self.part, user=self.user, movement_type="Inward", quantity_changed=10
        )

        # Refresh part from database
        self.part.refresh_from_db()

        # Check that last_outward_date was not changed
        self.assertEqual(self.part.last_outward_date, initial_date)

    def test_create_transaction_helper_method(self):
        """Test the create_transaction helper method."""
        transaction = StockTransaction.create_transaction(
            part=self.part,
            user=self.user,
            movement_type="Outward",
            quantity=15,
            reason_project="Test Project",
            notes="Helper method test",
        )

        self.assertEqual(transaction.part, self.part)
        self.assertEqual(transaction.user, self.user)
        self.assertEqual(transaction.movement_type, "Outward")
        self.assertEqual(transaction.quantity_changed, 15)
        self.assertEqual(transaction.reason_project, "Test Project")
        self.assertEqual(transaction.notes, "Helper method test")

    def test_transaction_string_representation(self):
        """Test the string representation of StockTransaction."""
        transaction = StockTransaction.objects.create(
            part=self.part, user=self.user, movement_type="Inward", quantity_changed=25
        )

        expected_str = f"Inward - {self.part.name} (25)"
        self.assertEqual(str(transaction), expected_str)

    def test_transaction_ordering(self):
        """Test that transactions are ordered by date (most recent first)."""
        # Create transactions with slight delays
        transaction1 = StockTransaction.objects.create(
            part=self.part, user=self.user, movement_type="Inward", quantity_changed=10
        )

        transaction2 = StockTransaction.objects.create(
            part=self.part, user=self.user, movement_type="Outward", quantity_changed=5
        )

        transaction3 = StockTransaction.objects.create(
            part=self.part, user=self.user, movement_type="Inward", quantity_changed=20
        )

        # Get all transactions ordered by default ordering
        transactions = list(StockTransaction.objects.all())

        # Should be ordered by most recent first
        self.assertEqual(transactions[0], transaction3)
        self.assertEqual(transactions[1], transaction2)
        self.assertEqual(transactions[2], transaction1)

    def test_part_relationship(self):
        """Test the relationship between Part and StockTransaction."""
        # Create multiple transactions for the same part
        transaction1 = StockTransaction.objects.create(
            part=self.part, user=self.user, movement_type="Inward", quantity_changed=100
        )

        transaction2 = StockTransaction.objects.create(
            part=self.part, user=self.user, movement_type="Outward", quantity_changed=25
        )

        # Test reverse relationship
        part_transactions = self.part.stock_transactions.all()
        self.assertEqual(part_transactions.count(), 2)
        self.assertIn(transaction1, part_transactions)
        self.assertIn(transaction2, part_transactions)

    def test_user_relationship(self):
        """Test the relationship between User and StockTransaction."""
        # Create multiple transactions for the same user
        transaction1 = StockTransaction.objects.create(
            part=self.part, user=self.user, movement_type="Inward", quantity_changed=50
        )

        transaction2 = StockTransaction.objects.create(
            part=self.part, user=self.user, movement_type="Outward", quantity_changed=10
        )

        # Test reverse relationship
        user_transactions = self.user.stock_transactions.all()
        self.assertEqual(user_transactions.count(), 2)
        self.assertIn(transaction1, user_transactions)
        self.assertIn(transaction2, user_transactions)

    def test_long_reason_project_field(self):
        """Test that reason_project field handles long strings correctly."""
        long_reason = "A" * 255  # Maximum length

        transaction = StockTransaction.objects.create(
            part=self.part,
            user=self.user,
            movement_type="Inward",
            quantity_changed=10,
            reason_project=long_reason,
        )

        self.assertEqual(transaction.reason_project, long_reason)
        self.assertEqual(len(transaction.reason_project), 255)

    def test_long_notes_field(self):
        """Test that notes field handles long text correctly."""
        long_notes = "This is a very long note. " * 100  # Long text

        transaction = StockTransaction.objects.create(
            part=self.part,
            user=self.user,
            movement_type="Inward",
            quantity_changed=10,
            notes=long_notes,
        )

        self.assertEqual(transaction.notes, long_notes)

    def test_api_url_method(self):
        """Test that get_api_url returns the correct URL."""
        url = StockTransaction.get_api_url()
        self.assertEqual(url, "/api/stock/transactions/")  # Expected API endpoint

    def test_absolute_url_method(self):
        """Test the get_absolute_url method."""
        transaction = StockTransaction.objects.create(
            part=self.part, user=self.user, movement_type="Inward", quantity_changed=10
        )

        url = transaction.get_absolute_url()
        expected_url = f"/stock/transaction/{transaction.id}"
        self.assertIn(expected_url, url)
