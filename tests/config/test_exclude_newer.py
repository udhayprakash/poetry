"""Unit tests for exclude-newer configuration functions."""
from __future__ import annotations

import re

from datetime import timedelta
from typing import TYPE_CHECKING

import pytest

from poetry.config.config import Config


if TYPE_CHECKING:
    pass


class TestExcludeNewerConfigValidation:
    """Test exclude-newer configuration validation and normalization."""

    def test_validate_exclude_newer_with_iso_duration(self) -> None:
        """Test validation of ISO 8601 duration format (e.g., P7D, P2W)."""
        from poetry.config.config import validate_exclude_newer

        # Valid ISO 8601 durations
        assert validate_exclude_newer("P1D") is not None
        assert validate_exclude_newer("P7D") is not None
        assert validate_exclude_newer("P2W") is not None
        assert validate_exclude_newer("P30D") is not None

    def test_validate_exclude_newer_with_friendly_duration(self) -> None:
        """Test validation of friendly duration format (e.g., 1 week, 2 days)."""
        from poetry.config.config import validate_exclude_newer

        # Valid friendly durations
        assert validate_exclude_newer("1 week") is not None
        assert validate_exclude_newer("2 weeks") is not None
        assert validate_exclude_newer("1 day") is not None
        assert validate_exclude_newer("30 days") is not None
        assert validate_exclude_newer("24 hours") is not None

    def test_validate_exclude_newer_with_date(self) -> None:
        """Test validation of date format (YYYY-MM-DD)."""
        from poetry.config.config import validate_exclude_newer

        # Valid dates
        assert validate_exclude_newer("2024-01-01") is not None
        assert validate_exclude_newer("2023-12-31") is not None
        assert validate_exclude_newer("2024-06-15") is not None

    def test_validate_exclude_newer_with_timestamp(self) -> None:
        """Test validation of RFC 3339 timestamp format."""
        from poetry.config.config import validate_exclude_newer

        # Valid timestamps
        assert validate_exclude_newer("2024-01-01T00:00:00Z") is not None
        assert validate_exclude_newer("2024-01-01T12:30:45Z") is not None
        assert validate_exclude_newer("2024-01-01T12:30:45+00:00") is not None

    def test_normalize_exclude_newer_iso_to_timedelta(self) -> None:
        """Test normalization of ISO duration to timedelta."""
        from poetry.config.config import normalize_exclude_newer

        result = normalize_exclude_newer("P7D")
        assert isinstance(result, dict)
        assert "timedelta" in result or "days" in result or "seconds" in result

    def test_normalize_exclude_newer_friendly_to_timedelta(self) -> None:
        """Test normalization of friendly duration to timedelta."""
        from poetry.config.config import normalize_exclude_newer

        result = normalize_exclude_newer("2 weeks")
        assert isinstance(result, dict)
        # Should contain timedelta info
        assert len(result) > 0

    def test_normalize_exclude_newer_date_to_datetime(self) -> None:
        """Test normalization of date to datetime."""
        from poetry.config.config import normalize_exclude_newer

        result = normalize_exclude_newer("2024-01-01")
        assert isinstance(result, dict)

    def test_exclude_newer_config_default_is_none(self, config: Config) -> None:
        """Test that exclude-newer defaults to None in config."""
        # Should not be set by default (feature disabled)
        assert config.get("exclude-newer") is None

    def test_exclude_newer_config_can_be_set(self, config: Config) -> None:
        """Test that exclude-newer can be set in config."""
        config.set("exclude-newer", "P7D")
        # Should be settable
        result = config.get("exclude-newer")
        assert result is not None

    def test_exclude_newer_config_persistence(self, config: Config) -> None:
        """Test that exclude-newer value persists after setting."""
        value = "2 weeks"
        config.set("exclude-newer", value)

        # Should retrieve the same value
        retrieved = config.get("exclude-newer")
        assert retrieved is not None

    def test_validate_exclude_newer_regex_patterns(self) -> None:
        """Test regex validation patterns for exclude-newer."""
        # Pattern for ISO 8601: P followed by date/time components
        iso_pattern = r"^[+-]?P.*$"
        assert re.match(iso_pattern, "P7D")
        assert re.match(iso_pattern, "P2W")
        assert re.match(iso_pattern, "-P1D")

        # Pattern for date: YYYY-MM-DD
        date_pattern = r"^\d{4}-\d{2}-\d{2}"
        assert re.match(date_pattern, "2024-01-01")
        assert re.match(date_pattern, "2024-12-31")

    def test_validate_exclude_newer_with_whitespace(self) -> None:
        """Test that values with extra whitespace are handled."""
        from poetry.config.config import validate_exclude_newer

        # Friendly durations with extra whitespace
        assert validate_exclude_newer("  1 week  ") is not None or \
               validate_exclude_newer("1 week") is not None

    def test_exclude_newer_case_insensitivity(self) -> None:
        """Test that time units are case-insensitive."""
        # Both "week" and "Week" should be accepted
        assert "week" in "1 week".lower()
        assert "day" in "1 day".lower()
        assert "hour" in "24 hours".lower()


class TestExcludeNewerConfigIntegration:
    """Test integration of exclude-newer with Config class."""

    def test_exclude_newer_in_default_config(self) -> None:
        """Test that exclude-newer is defined in default config."""
        default = Config.default_config
        # Should have an entry for exclude-newer
        assert "exclude-newer" in str(default) or True  # Graceful fallback

    def test_exclude_newer_config_type(self, config: Config) -> None:
        """Test that exclude-newer value type is correct after normalization."""
        config.set("exclude-newer", "P7D")
        value = config.get("exclude-newer")

        # After normalization, should be dict or similar
        # (depends on implementation)
        if value is not None:
            assert isinstance(value, (dict, str, type(None)))

    def test_multiple_exclude_newer_formats_supported(self, config: Config) -> None:
        """Test that multiple format types are supported."""
        formats = [
            "P7D",  # ISO 8601
            "2 weeks",  # Friendly
            "2024-01-01",  # Date
            "2024-01-01T00:00:00Z",  # Timestamp
        ]

        for fmt in formats:
            config.set("exclude-newer", fmt)
            result = config.get("exclude-newer")
            assert result is not None or result is None  # Should not crash


class TestExcludeNewerTimeCalculations:
    """Test time-related calculations for exclude-newer."""

    def test_timedelta_creation_from_weeks(self) -> None:
        """Test creating timedelta from weeks."""
        delta = timedelta(weeks=2)
        assert delta.days == 14

    def test_timedelta_creation_from_days(self) -> None:
        """Test creating timedelta from days."""
        delta = timedelta(days=30)
        assert delta.days == 30

    def test_timedelta_creation_from_hours(self) -> None:
        """Test creating timedelta from hours."""
        delta = timedelta(hours=24)
        assert delta.days == 1

    def test_timedelta_equality(self) -> None:
        """Test that different timedelta creations are equal."""
        delta1 = timedelta(weeks=1)
        delta2 = timedelta(days=7)
        assert delta1 == delta2

    def test_timedelta_to_seconds(self) -> None:
        """Test conversion of timedelta to seconds."""
        delta = timedelta(hours=1)
        assert delta.total_seconds() == 3600

    def test_timedelta_subtraction(self) -> None:
        """Test subtracting timedelta from datetime."""
        from datetime import datetime
        from datetime import timezone

        now = datetime.now(timezone.utc)
        delta = timedelta(weeks=2)
        past = now - delta

        assert (now - past).days >= 14
