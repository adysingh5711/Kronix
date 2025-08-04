"""Validation tests for Kronix LIMS StockTransaction model."""

from django.test import TestCase
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
from django.db import IntegrityError

from part.models import Part, PartCategory
from stock.models import StockTransaction


class StockTransactionValidationTest(TestCase):
    """Test validation rules for StockTransaction model."""

    def setUp(self):
        """Set up test data."""
        self.category = PartCategory.objects.create(
            name="Test Category", description="Category for testing"
        )

        self.part = Part.objects.create(
            name="Test Part",
            description="Part for testing",
            category=self.category,
            datasheet_link="https://example.com/test.pdf",
            critical_low_threshold=10,
        )

        self.user = User.objects.create_user(
            username="testuser", email="test@example.com", password="testpass123"
        )

    def test_part_required(self):
        """Test that part field is required."""
        transaction = StockTransaction(
            # part=self.part,  # Missing required field
            user=self.user,
            movement_type="Inward",
            quantity_changed=10,
        )

        with self.assertRaises(IntegrityError):
            transaction.save()

    def test_movement_type_required(self):
        """Test that movement_type field is required."""
        transaction = StockTransaction(
            part=self.part,
            user=self.user,
            # movement_type='Inward',  # Missing required field
            quantity_changed=10,
        )

        with self.assertRaises(IntegrityError):
            transaction.save()

    def test_quantity_changed_required(self):
        """Test that quantity_changed field is required."""
        transaction = StockTransaction(
            part=self.part,
            user=self.user,
            movement_type="Inward",
            # quantity_changed=10  # Missing required field
        )

        with self.assertRaises(IntegrityError):
            transaction.save()

    def test_valid_movement_types(self):
        """Test that only valid movement types are accepted."""
        valid_types = ["Inward", "Outward"]

        for movement_type in valid_types:
            transaction = StockTransaction(
                part=self.part,
                user=self.user,
                movement_type=movement_type,
                quantity_changed=10,
            )

            try:
                transaction.full_clean()
                transaction.save()
                # Clean up for next iteration
                transaction.delete()
            except ValidationError:
                self.fail(f"Valid movement type '{movement_type}' was rejected")

    def test_invalid_movement_types(self):
        """Test that invalid movement types are rejected."""
        invalid_types = ["Invalid", "Up", "Down", "Transfer", "", None]

        for movement_type in invalid_types:
            transaction = StockTransaction(
                part=self.part,
                user=self.user,
                movement_type=movement_type,
                quantity_changed=10,
            )

            with self.assertRaises((ValidationError, IntegrityError)):
                transaction.full_clean()

    def test_positive_quantity_validation(self):
        """Test that quantity must be positive."""
        valid_quantities = [1, 5, 10, 100, 1000]

        for quantity in valid_quantities:
            transaction = StockTransaction(
                part=self.part,
                user=self.user,
                movement_type="Inward",
                quantity_changed=quantity,
            )

            try:
                transaction.full_clean()
                transaction.save()
                # Clean up for next iteration
                transaction.delete()
            except ValidationError:
                self.fail(f"Valid quantity {quantity} was rejected")

    def test_invalid_quantities(self):
        """Test that invalid quantities are rejected."""
        invalid_quantities = [0, -1, -10, -100]

        for quantity in invalid_quantities:
            transaction = StockTransaction(
                part=self.part,
                user=self.user,
                movement_type="Inward",
                quantity_changed=quantity,
            )

            with self.assertRaises(ValidationError):
                transaction.full_clean()

    def test_reason_project_max_length(self):
        """Test that reason_project respects max_length constraint."""
        # Test at max length (255 characters)
        max_length_reason = "A" * 255

        transaction = StockTransaction(
            part=self.part,
            user=self.user,
            movement_type="Inward",
            quantity_changed=10,
            reason_project=max_length_reason,
        )

        try:
            transaction.full_clean()
            transaction.save()
            self.assertEqual(len(transaction.reason_project), 255)
        except ValidationError:
            self.fail("Reason at max length should be valid")

    def test_reason_project_over_max_length(self):
        """Test that reason_project over max length is rejected."""
        over_max_reason = "A" * 256  # Over 255 character limit

        transaction = StockTransaction(
            part=self.part,
            user=self.user,
            movement_type="Inward",
            quantity_changed=10,
            reason_project=over_max_reason,
        )

        with self.assertRaises(ValidationError):
            transaction.full_clean()

    def test_notes_field_unlimited_length(self):
        """Test that notes field can handle long text."""
        long_notes = "This is a very long note. " * 1000  # Very long text

        transaction = StockTransaction(
            part=self.part,
            user=self.user,
            movement_type="Inward",
            quantity_changed=10,
            notes=long_notes,
        )

        try:
            transaction.full_clean()
            transaction.save()
            self.assertEqual(transaction.notes, long_notes)
        except ValidationError:
            self.fail("Long notes should be accepted")

    def test_user_can_be_null(self):
        """Test that user field can be null (for system transactions)."""
        transaction = StockTransaction(
            part=self.part,
            user=None,  # Null user for system transaction
            movement_type="Inward",
            quantity_changed=10,
            reason_project="System adjustment",
        )

        try:
            transaction.full_clean()
            transaction.save()
            self.assertIsNone(transaction.user)
        except ValidationError:
            self.fail("Null user should be allowed for system transactions")

    def test_cascade_delete_with_part(self):
        """Test that transactions are deleted when part is deleted."""
        transaction = StockTransaction.objects.create(
            part=self.part, user=self.user, movement_type="Inward", quantity_changed=10
        )

        transaction_id = transaction.id

        # Delete the part
        self.part.delete()

        # Transaction should be deleted due to CASCADE
        with self.assertRaises(StockTransaction.DoesNotExist):
            StockTransaction.objects.get(id=transaction_id)

    def test_set_null_with_user_delete(self):
        """Test that user field is set to null when user is deleted."""
        transaction = StockTransaction.objects.create(
            part=self.part, user=self.user, movement_type="Inward", quantity_changed=10
        )

        # Delete the user
        self.user.delete()

        # Refresh transaction from database
        transaction.refresh_from_db()

        # User should be set to null
        self.assertIsNone(transaction.user)

    def test_clean_method_validation(self):
        """Test the custom clean method validation."""
        # Test with valid data
        transaction = StockTransaction(
            part=self.part, user=self.user, movement_type="Inward", quantity_changed=10
        )

        try:
            transaction.clean()
        except ValidationError:
            self.fail("Valid transaction should pass clean validation")

    def test_clean_method_invalid_movement_type(self):
        """Test clean method with invalid movement type."""
        transaction = StockTransaction(
            part=self.part, user=self.user, movement_type="Invalid", quantity_changed=10
        )

        with self.assertRaises(ValidationError) as context:
            transaction.clean()

        self.assertIn("movement_type", context.exception.message_dict)

    def test_clean_method_invalid_quantity(self):
        """Test clean method with invalid quantity."""
        transaction = StockTransaction(
            part=self.part, user=self.user, movement_type="Inward", quantity_changed=0
        )

        with self.assertRaises(ValidationError) as context:
            transaction.clean()

        self.assertIn("quantity_changed", context.exception.message_dict)

    def test_model_constraints(self):
        """Test that model constraints are properly enforced."""
        # Create a valid transaction first
        transaction = StockTransaction.objects.create(
            part=self.part, user=self.user, movement_type="Inward", quantity_changed=10
        )

        # Verify it was created successfully
        self.assertIsNotNone(transaction.id)
        self.assertIsNotNone(transaction.transaction_date)

    def test_related_name_functionality(self):
        """Test that related names work correctly."""
        # Create transactions
        transaction1 = StockTransaction.objects.create(
            part=self.part, user=self.user, movement_type="Inward", quantity_changed=10
        )

        transaction2 = StockTransaction.objects.create(
            part=self.part, user=self.user, movement_type="Outward", quantity_changed=5
        )

        # Test part.stock_transactions relationship
        part_transactions = self.part.stock_transactions.all()
        self.assertEqual(part_transactions.count(), 2)
        self.assertIn(transaction1, part_transactions)
        self.assertIn(transaction2, part_transactions)

        # Test user.stock_transactions relationship
        user_transactions = self.user.stock_transactions.all()
        self.assertEqual(user_transactions.count(), 2)
        self.assertIn(transaction1, user_transactions)
        self.assertIn(transaction2, user_transactions)
