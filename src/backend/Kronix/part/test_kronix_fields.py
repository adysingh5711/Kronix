"""Unit tests for Kronix LIMS custom fields in the Part model."""

from django.test import TestCase
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import datetime

from part.models import Part, PartCategory


class KronixPartFieldsTest(TestCase):
    """Test cases for Kronix LIMS custom fields."""

    def setUp(self):
        """Set up test data."""
        self.category = PartCategory.objects.create(
            name="Electronics", description="Electronic components"
        )

    def test_datasheet_link_required(self):
        """Test that datasheet_link is required."""
        # Test creating part without datasheet_link should fail
        with self.assertRaises(ValidationError):
            part = Part(
                name="Test Component",
                description="Test component without datasheet",
                category=self.category,
                critical_low_threshold=10,
                # Missing datasheet_link
            )
            part.full_clean()

    def test_datasheet_link_valid_url(self):
        """Test that datasheet_link accepts valid URLs."""
        valid_urls = [
            "https://example.com/datasheet.pdf",
            "http://manufacturer.com/docs/component.pdf",
            "https://docs.google.com/document/d/123456789",
            "ftp://files.company.com/datasheets/part.pdf",
        ]

        for url in valid_urls:
            part = Part(
                name=f"Test Component {url[-10:]}",
                description="Test component with valid URL",
                category=self.category,
                datasheet_link=url,
                critical_low_threshold=10,
            )
            try:
                part.full_clean()
                part.save()
                self.assertEqual(part.datasheet_link, url)
            except ValidationError:
                self.fail(f"Valid URL {url} was rejected")

    def test_datasheet_link_invalid_url(self):
        """Test that datasheet_link rejects invalid URLs."""
        invalid_urls = ["not-a-url", "just-text", "http://", "https://", ""]

        for url in invalid_urls:
            part = Part(
                name=f"Test Component {len(url)}",
                description="Test component with invalid URL",
                category=self.category,
                datasheet_link=url,
                critical_low_threshold=10,
            )
            with self.assertRaises(ValidationError):
                part.full_clean()

    def test_critical_low_threshold_default(self):
        """Test that critical_low_threshold has correct default value."""
        part = Part.objects.create(
            name="Test Component",
            description="Test component",
            category=self.category,
            datasheet_link="https://example.com/datasheet.pdf",
        )
        self.assertEqual(part.critical_low_threshold, 0)

    def test_critical_low_threshold_positive_values(self):
        """Test that critical_low_threshold accepts positive values."""
        valid_thresholds = [0, 1, 10, 100, 1000, 9999]

        for threshold in valid_thresholds:
            part = Part(
                name=f"Test Component {threshold}",
                description="Test component",
                category=self.category,
                datasheet_link="https://example.com/datasheet.pdf",
                critical_low_threshold=threshold,
            )
            try:
                part.full_clean()
                part.save()
                self.assertEqual(part.critical_low_threshold, threshold)
            except ValidationError:
                self.fail(f"Valid threshold {threshold} was rejected")

    def test_critical_low_threshold_negative_values(self):
        """Test that critical_low_threshold rejects negative values."""
        invalid_thresholds = [-1, -10, -100]

        for threshold in invalid_thresholds:
            part = Part(
                name=f"Test Component {abs(threshold)}",
                description="Test component",
                category=self.category,
                datasheet_link="https://example.com/datasheet.pdf",
                critical_low_threshold=threshold,
            )
            with self.assertRaises(ValidationError):
                part.full_clean()

    def test_last_outward_date_optional(self):
        """Test that last_outward_date is optional."""
        part = Part.objects.create(
            name="Test Component",
            description="Test component",
            category=self.category,
            datasheet_link="https://example.com/datasheet.pdf",
            critical_low_threshold=10,
        )
        self.assertIsNone(part.last_outward_date)

    def test_last_outward_date_accepts_datetime(self):
        """Test that last_outward_date accepts datetime values."""
        test_datetime = timezone.now()

        part = Part.objects.create(
            name="Test Component",
            description="Test component",
            category=self.category,
            datasheet_link="https://example.com/datasheet.pdf",
            critical_low_threshold=10,
            last_outward_date=test_datetime,
        )

        self.assertEqual(part.last_outward_date, test_datetime)

    def test_part_creation_with_all_custom_fields(self):
        """Test creating a part with all custom fields."""
        test_datetime = timezone.now()

        part = Part.objects.create(
            name="Complete Test Component",
            description="Test component with all custom fields",
            category=self.category,
            datasheet_link="https://example.com/complete-datasheet.pdf",
            critical_low_threshold=25,
            last_outward_date=test_datetime,
        )

        # Verify all fields are saved correctly
        saved_part = Part.objects.get(pk=part.pk)
        self.assertEqual(saved_part.name, "Complete Test Component")
        self.assertEqual(
            saved_part.datasheet_link, "https://example.com/complete-datasheet.pdf"
        )
        self.assertEqual(saved_part.critical_low_threshold, 25)
        self.assertEqual(saved_part.last_outward_date, test_datetime)

    def test_part_str_representation(self):
        """Test that the Part string representation works with custom fields."""
        part = Part.objects.create(
            name="String Test Component",
            description="Test component for string representation",
            category=self.category,
            datasheet_link="https://example.com/string-test.pdf",
            critical_low_threshold=15,
        )

        # The __str__ method should still work
        str_repr = str(part)
        self.assertIn("String Test Component", str_repr)
        self.assertIn("Test component for string representation", str_repr)

    def test_custom_fields_in_admin(self):
        """Test that custom fields are accessible for admin interface."""
        part = Part.objects.create(
            name="Admin Test Component",
            description="Test component for admin",
            category=self.category,
            datasheet_link="https://example.com/admin-test.pdf",
            critical_low_threshold=20,
        )

        # Verify fields are accessible via model instance
        self.assertTrue(hasattr(part, "datasheet_link"))
        self.assertTrue(hasattr(part, "critical_low_threshold"))
        self.assertTrue(hasattr(part, "last_outward_date"))

        # Verify field verbose names
        datasheet_field = Part._meta.get_field("datasheet_link")
        threshold_field = Part._meta.get_field("critical_low_threshold")
        outward_field = Part._meta.get_field("last_outward_date")

        self.assertEqual(str(datasheet_field.verbose_name), "Datasheet Link")
        self.assertEqual(str(threshold_field.verbose_name), "Critical Low Threshold")
        self.assertEqual(str(outward_field.verbose_name), "Last Outward Movement")

    def test_datasheet_link_max_length(self):
        """Test that datasheet_link respects max_length constraint."""
        # Test URL at max length (500 characters)
        long_url = "https://example.com/" + "a" * (500 - len("https://example.com/"))

        part = Part(
            name="Long URL Test",
            description="Test component with long URL",
            category=self.category,
            datasheet_link=long_url,
            critical_low_threshold=10,
        )

        try:
            part.full_clean()
            part.save()
            self.assertEqual(len(part.datasheet_link), 500)
        except ValidationError:
            self.fail("URL at max length should be valid")

        # Test URL over max length should fail
        too_long_url = long_url + "x"

        part_too_long = Part(
            name="Too Long URL Test",
            description="Test component with too long URL",
            category=self.category,
            datasheet_link=too_long_url,
            critical_low_threshold=10,
        )

        with self.assertRaises(ValidationError):
            part_too_long.full_clean()
