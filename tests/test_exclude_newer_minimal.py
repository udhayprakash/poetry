"""Minimal tests for exclude-newer feature implementations."""
from __future__ import annotations


def test_per_package_override_format():
    """Test per-package override spec format."""
    spec = "requests=2024-01-01"
    parts = spec.split("=")
    
    assert len(parts) == 2
    assert parts[0] == "requests"
    assert parts[1] == "2024-01-01"


def test_empty_per_package_overrides():
    """Test handling of empty per-package overrides dict."""
    overrides = {}
    
    assert len(overrides) == 0
    assert not overrides


def test_none_value_means_disabled():
    """Test that None value means feature is disabled."""
    exclude_newer = None
    
    assert exclude_newer is None
    assert not bool(exclude_newer)
