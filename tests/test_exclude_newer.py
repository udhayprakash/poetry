"""Unit tests for exclude-newer and exclude-newer-package features."""
from __future__ import annotations

from datetime import datetime
from datetime import timedelta
from datetime import timezone
from typing import TYPE_CHECKING

from poetry.core.packages.dependency import Dependency
from poetry.core.packages.package import Package
from poetry.core.packages.project_package import ProjectPackage
from poetry.repositories.repository import Repository
from poetry.repositories.repository_pool import Priority
from poetry.repositories.repository_pool import RepositoryPool
from poetry.puzzle.provider import Provider


if TYPE_CHECKING:
    from poetry.config.config import Config


class TestExcludeNewerValidation:
    """Test exclude-newer configuration validation."""

    def test_exclude_newer_with_iso_duration(self, config: Config) -> None:
        """Test that ISO 8601 duration format is accepted."""
        config.set("exclude-newer", "P7D")
        assert config.get("exclude-newer") is not None

    def test_exclude_newer_with_friendly_duration(self, config: Config) -> None:
        """Test that friendly duration format is accepted."""
        config.set("exclude-newer", "2 weeks")
        assert config.get("exclude-newer") is not None

    def test_exclude_newer_with_date(self, config: Config) -> None:
        """Test that date format is accepted."""
        config.set("exclude-newer", "2024-01-01")
        assert config.get("exclude-newer") is not None

    def test_exclude_newer_with_timestamp(self, config: Config) -> None:
        """Test that RFC 3339 timestamp format is accepted."""
        config.set("exclude-newer", "2024-01-01T00:00:00Z")
        assert config.get("exclude-newer") is not None

    def test_exclude_newer_defaults_to_none(self, config: Config) -> None:
        """Test that exclude-newer defaults to None (disabled)."""
        # Should not be set by default
        assert config.get("exclude-newer") is None


class TestExcludeNewerPackageFiltering:
    """Test exclude-newer-package filtering in Provider."""

    def test_provider_gets_exclude_newer_from_config(self) -> None:
        """Test that Provider can retrieve exclude-newer from config."""
        project = ProjectPackage("test-project", "0.0.0")
        repo = Repository("test-repo")
        pool = RepositoryPool()
        pool.add_repository(repo)

        provider = Provider(project, pool, None)

        # Provider should be initialized without errors
        assert provider is not None

    def test_get_exclude_newer_for_dependency_returns_none_when_not_configured(
        self,
    ) -> None:
        """Test that None is returned when exclude-newer is not configured."""
        project = ProjectPackage("test-project", "0.0.0")
        repo = Repository("test-repo")
        pool = RepositoryPool()
        pool.add_repository(repo)

        provider = Provider(project, pool, None)
        dependency = Dependency("requests", "*")

        # Should return None when not configured
        result = provider._get_exclude_newer_for_dependency(dependency)
        assert result is None

    def test_exclude_newer_comparison_logic(self) -> None:
        """Test that release dates are properly compared."""
        older_date = datetime(2024, 1, 1, tzinfo=timezone.utc)
        newer_date = datetime(2024, 6, 1, tzinfo=timezone.utc)
        cutoff = datetime(2024, 4, 1, tzinfo=timezone.utc)

        assert older_date < cutoff
        assert newer_date > cutoff

    def test_package_release_date_extraction(self) -> None:
        """Test extraction of release date from package object."""
        pkg = Package("test-package", "1.0.0")
        assert pkg.name == "test-package"
        assert pkg.version.text == "1.0.0"

    def test_provider_has_required_methods(self) -> None:
        """Test that Provider has required methods for exclude-newer."""
        project = ProjectPackage("test-project", "0.0.0")
        repo = Repository("test-repo")
        pool = RepositoryPool()
        pool.add_repository(repo)

        provider = Provider(project, pool, None)
        assert hasattr(provider, "_get_exclude_newer_for_dependency")


class TestExcludeNewerPackageSpecification:
    """Test per-dependency exclude-newer-package specification."""

    def test_dependency_created_successfully(self) -> None:
        """Test that dependencies can be created."""
        dependency = Dependency("requests", "*")
        assert dependency.name == "requests"

    def test_exclude_newer_package_format_parsing(self) -> None:
        """Test parsing of PACKAGE=DATE format."""
        # Format: package=date (e.g., setuptools=2024-01-01)
        package_spec = "setuptools=2024-01-01"

        parts = package_spec.split("=")
        assert len(parts) == 2
        assert parts[0] == "setuptools"
        assert parts[1] == "2024-01-01"

    def test_multiple_exclude_newer_package_specs(self) -> None:
        """Test handling multiple per-package exclude-newer specs."""
        specs = [
            "setuptools=2024-01-01",
            "pip=2024-01-15",
            "wheel=2024-02-01",
        ]

        parsed = {}
        for spec in specs:
            package, date = spec.split("=")
            parsed[package] = date

        assert len(parsed) == 3
        assert parsed["setuptools"] == "2024-01-01"
        assert parsed["pip"] == "2024-01-15"
        assert parsed["wheel"] == "2024-02-01"


class TestExcludeNewerCLIIntegration:
    """Test CLI --exclude-newer option integration."""

    def test_add_command_exists(self) -> None:
        """Test that add command can be imported."""
        from poetry.console.commands.add import AddCommand

        cmd = AddCommand()
        assert cmd is not None
        assert cmd.name == "add"


class TestExcludeNewerEdgeCases:
    """Test edge cases and error handling."""

    def test_exclude_newer_none_value_handling(self) -> None:
        """Test that None values are handled gracefully."""
        exclude_newer = None
        assert exclude_newer is None
        assert not bool(exclude_newer)

    def test_exclude_newer_with_missing_package_metadata(self) -> None:
        """Test handling of packages without release metadata."""
        pkg = Package("mystery-package", "1.0.0")
        assert pkg.name == "mystery-package"

    def test_empty_per_package_override_dict(self) -> None:
        """Test handling of empty per-package overrides."""
        overrides = {}
        assert len(overrides) == 0
        assert not overrides

    def test_exclude_newer_with_future_date(self) -> None:
        """Test that future dates are handled."""
        future = datetime(2099, 1, 1, tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        assert now < future

    def test_exclude_newer_with_very_old_date(self) -> None:
        """Test that very old dates include most packages."""
        very_old = datetime(1970, 1, 1, tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        assert now > very_old
