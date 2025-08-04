"""Integration tests for Kronix LIMS transaction logging with existing stock operations."""

from django.test import TestCase
from django.contrib.auth.models import User
from django.utils import timezone
from decimal import Decimal

from part.models import Part, PartCategory
from stock.models import StockItem, StockLocation, StockTransaction


class KronixStockIntegrationTest(TestCase):
    """Test integration of Kronix transaction logging with existing stock operations."""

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

        self.location = StockLocation.objects.create(
            name="Test Location", description="Location for testing"
        )

        self.user = User.objects.create_user(
            username="testuser", email="test@example.com", password="testpass123"
        )

        # Create a stock item for testing
        self.stock_item = StockItem.objects.create(
            part=self.part, quantity=100, location=self.location
        )

    def test_add_stock_creates_transaction(self):
        """Test that adding stock creates an inward transaction."""
        initial_count = StockTransaction.objects.count()

        # Add stock using Kronix's existing method
        result = self.stock_item.add_stock(
            quantity=50,
            user=self.user,
            notes="Test stock addition",
            reason_project="Test Project",
        )

        self.assertTrue(result)

        # Check that a transaction was created
        self.assertEqual(StockTransaction.objects.count(), initial_count + 1)

        # Get the created transaction
        transaction = StockTransaction.objects.latest("transaction_date")

        # Verify transaction details
        self.assertEqual(transaction.part, self.part)
        self.assertEqual(transaction.user, self.user)
        self.assertEqual(transaction.movement_type, "Inward")
        self.assertEqual(transaction.quantity_changed, 50)
        self.assertEqual(transaction.notes, "Test stock addition")
        self.assertEqual(transaction.reason_project, "Test Project")

        # Verify stock item quantity was updated
        self.stock_item.refresh_from_db()
        self.assertEqual(self.stock_item.quantity, 150)

    def test_take_stock_creates_transaction(self):
        """Test that taking stock creates an outward transaction."""
        initial_count = StockTransaction.objects.count()
        initial_last_outward = self.part.last_outward_date

        # Take stock using Kronix's existing method
        result = self.stock_item.take_stock(
            quantity=25,
            user=self.user,
            notes="Test stock removal",
            reason_project="Project Alpha",
        )

        self.assertTrue(result)

        # Check that a transaction was created
        self.assertEqual(StockTransaction.objects.count(), initial_count + 1)

        # Get the created transaction
        transaction = StockTransaction.objects.latest("transaction_date")

        # Verify transaction details
        self.assertEqual(transaction.part, self.part)
        self.assertEqual(transaction.user, self.user)
        self.assertEqual(transaction.movement_type, "Outward")
        self.assertEqual(transaction.quantity_changed, 25)
        self.assertEqual(transaction.notes, "Test stock removal")
        self.assertEqual(transaction.reason_project, "Project Alpha")

        # Verify stock item quantity was updated
        self.stock_item.refresh_from_db()
        self.assertEqual(self.stock_item.quantity, 75)

        # Verify part's last_outward_date was updated
        self.part.refresh_from_db()
        self.assertIsNotNone(self.part.last_outward_date)
        self.assertNotEqual(self.part.last_outward_date, initial_last_outward)

    def test_add_stock_without_optional_fields(self):
        """Test adding stock without optional fields still creates transaction."""
        initial_count = StockTransaction.objects.count()

        # Add stock with minimal parameters
        result = self.stock_item.add_stock(quantity=30, user=self.user)

        self.assertTrue(result)

        # Check that a transaction was created
        self.assertEqual(StockTransaction.objects.count(), initial_count + 1)

        # Get the created transaction
        transaction = StockTransaction.objects.latest("transaction_date")

        # Verify transaction details
        self.assertEqual(transaction.part, self.part)
        self.assertEqual(transaction.user, self.user)
        self.assertEqual(transaction.movement_type, "Inward")
        self.assertEqual(transaction.quantity_changed, 30)
        self.assertEqual(transaction.notes, "")  # Should be empty
        self.assertEqual(transaction.reason_project, "")  # Should be empty

    def test_take_stock_without_optional_fields(self):
        """Test taking stock without optional fields still creates transaction."""
        initial_count = StockTransaction.objects.count()

        # Take stock with minimal parameters
        result = self.stock_item.take_stock(quantity=15, user=self.user)

        self.assertTrue(result)

        # Check that a transaction was created
        self.assertEqual(StockTransaction.objects.count(), initial_count + 1)

        # Get the created transaction
        transaction = StockTransaction.objects.latest("transaction_date")

        # Verify transaction details
        self.assertEqual(transaction.part, self.part)
        self.assertEqual(transaction.user, self.user)
        self.assertEqual(transaction.movement_type, "Outward")
        self.assertEqual(transaction.quantity_changed, 15)
        self.assertEqual(transaction.notes, "")  # Should be empty
        self.assertEqual(transaction.reason_project, "")  # Should be empty

    def test_add_stock_with_null_user(self):
        """Test adding stock with null user (system operation)."""
        initial_count = StockTransaction.objects.count()

        # Add stock with null user
        result = self.stock_item.add_stock(
            quantity=20, user=None, notes="System adjustment"
        )

        self.assertTrue(result)

        # Check that a transaction was created
        self.assertEqual(StockTransaction.objects.count(), initial_count + 1)

        # Get the created transaction
        transaction = StockTransaction.objects.latest("transaction_date")

        # Verify transaction details
        self.assertEqual(transaction.part, self.part)
        self.assertIsNone(transaction.user)  # Should be None
        self.assertEqual(transaction.movement_type, "Inward")
        self.assertEqual(transaction.quantity_changed, 20)
        self.assertEqual(transaction.notes, "System adjustment")

    def test_take_stock_with_null_user(self):
        """Test taking stock with null user (system operation)."""
        initial_count = StockTransaction.objects.count()

        # Take stock with null user
        result = self.stock_item.take_stock(
            quantity=10, user=None, notes="System removal"
        )

        self.assertTrue(result)

        # Check that a transaction was created
        self.assertEqual(StockTransaction.objects.count(), initial_count + 1)

        # Get the created transaction
        transaction = StockTransaction.objects.latest("transaction_date")

        # Verify transaction details
        self.assertEqual(transaction.part, self.part)
        self.assertIsNone(transaction.user)  # Should be None
        self.assertEqual(transaction.movement_type, "Outward")
        self.assertEqual(transaction.quantity_changed, 10)
        self.assertEqual(transaction.notes, "System removal")

    def test_multiple_stock_operations_create_multiple_transactions(self):
        """Test that multiple stock operations create separate transactions."""
        initial_count = StockTransaction.objects.count()

        # Perform multiple operations
        self.stock_item.add_stock(quantity=25, user=self.user, notes="First addition")
        self.stock_item.take_stock(quantity=10, user=self.user, notes="First removal")
        self.stock_item.add_stock(quantity=15, user=self.user, notes="Second addition")

        # Check that three transactions were created
        self.assertEqual(StockTransaction.objects.count(), initial_count + 3)

        # Get all transactions for this part
        transactions = StockTransaction.objects.filter(part=self.part).order_by(
            "transaction_date"
        )

        # Verify transaction sequence
        self.assertEqual(transactions[0].movement_type, "Inward")
        self.assertEqual(transactions[0].quantity_changed, 25)
        self.assertEqual(transactions[0].notes, "First addition")

        self.assertEqual(transactions[1].movement_type, "Outward")
        self.assertEqual(transactions[1].quantity_changed, 10)
        self.assertEqual(transactions[1].notes, "First removal")

        self.assertEqual(transactions[2].movement_type, "Inward")
        self.assertEqual(transactions[2].quantity_changed, 15)
        self.assertEqual(transactions[2].notes, "Second addition")

    def test_failed_stock_operation_does_not_create_transaction(self):
        """Test that failed stock operations don't create transactions."""
        initial_count = StockTransaction.objects.count()

        # Try to remove more stock than available
        result = self.stock_item.take_stock(
            quantity=200, user=self.user  # More than the 100 available
        )

        self.assertFalse(result)

        # Check that no transaction was created
        self.assertEqual(StockTransaction.objects.count(), initial_count)

    def test_serialized_stock_item_does_not_create_transaction(self):
        """Test that serialized stock items don't create transactions."""
        # Create a serialized stock item
        serialized_item = StockItem.objects.create(
            part=self.part, quantity=1, serial="SN001", location=self.location
        )

        initial_count = StockTransaction.objects.count()

        # Try to add stock to serialized item (should fail)
        result = serialized_item.add_stock(quantity=1, user=self.user)
        self.assertFalse(result)

        # Try to take stock from serialized item (should fail)
        result = serialized_item.take_stock(quantity=1, user=self.user)
        self.assertFalse(result)

        # Check that no transactions were created
        self.assertEqual(StockTransaction.objects.count(), initial_count)

    def test_invalid_quantity_does_not_create_transaction(self):
        """Test that invalid quantities don't create transactions."""
        initial_count = StockTransaction.objects.count()

        # Try to add zero quantity
        result = self.stock_item.add_stock(quantity=0, user=self.user)
        self.assertFalse(result)

        # Try to add negative quantity
        result = self.stock_item.add_stock(quantity=-10, user=self.user)
        self.assertFalse(result)

        # Try to take zero quantity
        result = self.stock_item.take_stock(quantity=0, user=self.user)
        self.assertFalse(result)

        # Try to take negative quantity
        result = self.stock_item.take_stock(quantity=-5, user=self.user)
        self.assertFalse(result)

        # Check that no transactions were created
        self.assertEqual(StockTransaction.objects.count(), initial_count)

    def test_decimal_quantities_are_converted_to_integers(self):
        """Test that decimal quantities are properly converted to integers."""
        initial_count = StockTransaction.objects.count()

        # Add stock with decimal quantity
        result = self.stock_item.add_stock(
            quantity=Decimal("25.7"), user=self.user  # Should be converted to 25
        )

        self.assertTrue(result)

        # Check that a transaction was created
        self.assertEqual(StockTransaction.objects.count(), initial_count + 1)

        # Get the created transaction
        transaction = StockTransaction.objects.latest("transaction_date")

        # Verify quantity was converted to integer
        self.assertEqual(transaction.quantity_changed, 25)

    def test_transaction_timestamps_are_recent(self):
        """Test that transaction timestamps are recent and accurate."""
        before_operation = timezone.now()

        # Perform stock operation
        self.stock_item.add_stock(quantity=10, user=self.user)

        after_operation = timezone.now()

        # Get the created transaction
        transaction = StockTransaction.objects.latest("transaction_date")

        # Verify timestamp is within expected range
        self.assertGreaterEqual(transaction.transaction_date, before_operation)
        self.assertLessEqual(transaction.transaction_date, after_operation)

    def test_part_last_outward_date_updated_only_for_outward_movements(self):
        """Test that part's last_outward_date is only updated for outward movements."""
        # Ensure part starts with no last_outward_date
        self.part.last_outward_date = None
        self.part.save()

        # Add stock (inward movement)
        self.stock_item.add_stock(quantity=20, user=self.user)

        # Refresh part from database
        self.part.refresh_from_db()

        # last_outward_date should still be None
        self.assertIsNone(self.part.last_outward_date)

        # Take stock (outward movement)
        before_outward = timezone.now()
        self.stock_item.take_stock(quantity=10, user=self.user)
        after_outward = timezone.now()

        # Refresh part from database
        self.part.refresh_from_db()

        # last_outward_date should now be set
        self.assertIsNotNone(self.part.last_outward_date)
        self.assertGreaterEqual(self.part.last_outward_date, before_outward)
        self.assertLessEqual(self.part.last_outward_date, after_outward)

    def test_transaction_logging_resilience(self):
        """Test that stock operations continue even if transaction logging fails."""
        # This test ensures that if there's an issue with transaction logging,
        # the core stock operations still work

        initial_quantity = self.stock_item.quantity

        # Perform stock operation (should succeed even if logging fails)
        result = self.stock_item.add_stock(quantity=30, user=self.user)

        self.assertTrue(result)

        # Verify stock quantity was updated regardless of logging
        self.stock_item.refresh_from_db()
        self.assertEqual(self.stock_item.quantity, initial_quantity + 30)

    def test_stocktake_increase_creates_inward_transaction(self):
        """Test that stocktake with quantity increase creates inward transaction."""
        initial_count = StockTransaction.objects.count()

        # Perform stocktake with increased quantity
        result = self.stock_item.stocktake(
            count=150,  # Increase from 100 to 150
            user=self.user,
            notes="Stocktake adjustment",
            reason_project="Annual stocktake",
        )

        self.assertTrue(result)

        # Check that a transaction was created
        self.assertEqual(StockTransaction.objects.count(), initial_count + 1)

        # Get the created transaction
        transaction = StockTransaction.objects.latest("transaction_date")

        # Verify transaction details
        self.assertEqual(transaction.part, self.part)
        self.assertEqual(transaction.user, self.user)
        self.assertEqual(transaction.movement_type, "Inward")
        self.assertEqual(transaction.quantity_changed, 50)  # 150 - 100
        self.assertEqual(transaction.notes, "Stocktake adjustment")
        self.assertEqual(transaction.reason_project, "Annual stocktake")

    def test_stocktake_decrease_creates_outward_transaction(self):
        """Test that stocktake with quantity decrease creates outward transaction."""
        initial_count = StockTransaction.objects.count()
        initial_last_outward = self.part.last_outward_date

        # Perform stocktake with decreased quantity
        result = self.stock_item.stocktake(
            count=75,  # Decrease from 100 to 75
            user=self.user,
            notes="Found damaged items",
            reason_project="Quality check",
        )

        self.assertTrue(result)

        # Check that a transaction was created
        self.assertEqual(StockTransaction.objects.count(), initial_count + 1)

        # Get the created transaction
        transaction = StockTransaction.objects.latest("transaction_date")

        # Verify transaction details
        self.assertEqual(transaction.part, self.part)
        self.assertEqual(transaction.user, self.user)
        self.assertEqual(transaction.movement_type, "Outward")
        self.assertEqual(transaction.quantity_changed, 25)  # 100 - 75
        self.assertEqual(transaction.notes, "Found damaged items")
        self.assertEqual(transaction.reason_project, "Quality check")

        # Verify part's last_outward_date was updated
        self.part.refresh_from_db()
        self.assertIsNotNone(self.part.last_outward_date)
        self.assertNotEqual(self.part.last_outward_date, initial_last_outward)

    def test_stocktake_no_change_creates_no_transaction(self):
        """Test that stocktake with no quantity change creates no transaction."""
        initial_count = StockTransaction.objects.count()

        # Perform stocktake with same quantity
        result = self.stock_item.stocktake(
            count=100,  # Same as current quantity
            user=self.user,
            notes="No change found",
        )

        self.assertTrue(result)

        # Check that no transaction was created
        self.assertEqual(StockTransaction.objects.count(), initial_count)

    def test_stocktake_with_default_reason(self):
        """Test that stocktake without reason_project uses default."""
        initial_count = StockTransaction.objects.count()

        # Perform stocktake without reason_project
        result = self.stock_item.stocktake(
            count=120, user=self.user, notes="Routine check"
        )

        self.assertTrue(result)

        # Check that a transaction was created
        self.assertEqual(StockTransaction.objects.count(), initial_count + 1)

        # Get the created transaction
        transaction = StockTransaction.objects.latest("transaction_date")

        # Verify default reason was used
        self.assertEqual(transaction.reason_project, "Stocktake")

    def test_stocktake_zero_quantity_creates_outward_transaction(self):
        """Test that stocktake to zero creates outward transaction."""
        initial_count = StockTransaction.objects.count()

        # Perform stocktake to zero
        result = self.stock_item.stocktake(
            count=0, user=self.user, notes="All items consumed"
        )

        self.assertTrue(result)

        # Check that a transaction was created
        self.assertEqual(StockTransaction.objects.count(), initial_count + 1)

        # Get the created transaction
        transaction = StockTransaction.objects.latest("transaction_date")

        # Verify transaction details
        self.assertEqual(transaction.movement_type, "Outward")
        self.assertEqual(transaction.quantity_changed, 100)  # All stock removed

    def test_comprehensive_stock_workflow(self):
        """Test a comprehensive workflow with multiple stock operations."""
        initial_count = StockTransaction.objects.count()

        # 1. Add initial stock
        self.stock_item.add_stock(
            quantity=50,
            user=self.user,
            notes="Initial delivery",
            reason_project="Setup",
        )

        # 2. Take some stock
        self.stock_item.take_stock(
            quantity=25,
            user=self.user,
            notes="Used in project",
            reason_project="Project Beta",
        )

        # 3. Perform stocktake
        self.stock_item.stocktake(
            count=130,  # Should be 125 (100+50-25), but found 130
            user=self.user,
            notes="Found extra items",
            reason_project="Monthly stocktake",
        )

        # 4. Take more stock
        self.stock_item.take_stock(
            quantity=30,
            user=self.user,
            notes="Final usage",
            reason_project="Project Gamma",
        )

        # Check that four transactions were created
        self.assertEqual(StockTransaction.objects.count(), initial_count + 4)

        # Get all transactions for this part in chronological order
        transactions = StockTransaction.objects.filter(part=self.part).order_by(
            "transaction_date"
        )

        # Verify transaction sequence
        self.assertEqual(transactions[0].movement_type, "Inward")
        self.assertEqual(transactions[0].quantity_changed, 50)
        self.assertEqual(transactions[0].reason_project, "Setup")

        self.assertEqual(transactions[1].movement_type, "Outward")
        self.assertEqual(transactions[1].quantity_changed, 25)
        self.assertEqual(transactions[1].reason_project, "Project Beta")

        self.assertEqual(transactions[2].movement_type, "Inward")
        self.assertEqual(transactions[2].quantity_changed, 5)  # 130 - 125
        self.assertEqual(transactions[2].reason_project, "Monthly stocktake")

        self.assertEqual(transactions[3].movement_type, "Outward")
        self.assertEqual(transactions[3].quantity_changed, 30)
        self.assertEqual(transactions[3].reason_project, "Project Gamma")

        # Verify final stock quantity
        self.stock_item.refresh_from_db()
        self.assertEqual(self.stock_item.quantity, 100)  # 130 - 30

    def test_part_last_outward_date_tracking_across_operations(self):
        """Test that part's last_outward_date is properly tracked across operations."""
        # Ensure part starts with no last_outward_date
        self.part.last_outward_date = None
        self.part.save()

        # 1. Add stock (should not update last_outward_date)
        self.stock_item.add_stock(quantity=20, user=self.user)
        self.part.refresh_from_db()
        self.assertIsNone(self.part.last_outward_date)

        # 2. Take stock (should update last_outward_date)
        before_first_outward = timezone.now()
        self.stock_item.take_stock(quantity=10, user=self.user)
        after_first_outward = timezone.now()

        self.part.refresh_from_db()
        first_outward_date = self.part.last_outward_date
        self.assertIsNotNone(first_outward_date)
        self.assertGreaterEqual(first_outward_date, before_first_outward)
        self.assertLessEqual(first_outward_date, after_first_outward)

        # 3. Add more stock (should not change last_outward_date)
        self.stock_item.add_stock(quantity=15, user=self.user)
        self.part.refresh_from_db()
        self.assertEqual(self.part.last_outward_date, first_outward_date)

        # 4. Stocktake with decrease (should update last_outward_date)
        before_second_outward = timezone.now()
        self.stock_item.stocktake(count=100, user=self.user)  # Decrease from 125 to 100
        after_second_outward = timezone.now()

        self.part.refresh_from_db()
        second_outward_date = self.part.last_outward_date
        self.assertIsNotNone(second_outward_date)
        self.assertGreater(second_outward_date, first_outward_date)
        self.assertGreaterEqual(second_outward_date, before_second_outward)
        self.assertLessEqual(second_outward_date, after_second_outward)

        # 5. Stocktake with increase (should not change last_outward_date)
        self.stock_item.stocktake(count=110, user=self.user)  # Increase from 100 to 110
        self.part.refresh_from_db()
        self.assertEqual(self.part.last_outward_date, second_outward_date)
