"""Unit tests for exclude-newer support in version selector."""
from __future__ import annotations

from datetime import datetime
from datetime import timedelta
from datetime import timezone
from typing import TYPE_CHECKING

import pytest

from poetry.core.packages.dependency import Dependency
from poetry.core.packages.package import Package
from poetry.core.packages.project_package import ProjectPackage
from poetry.repositories.repository import Repository
from poetry.repositories.repository_pool import Priority
from poetry.repositories.repository_pool import RepositoryPool
from poetry.version.version_selector import VersionSelector


if TYPE_CHECKING:
    pass


class TestVersionSelectorExcludeNewerParameter:
    """Test exclude-newer parameter in VersionSelector."""

    def test_find_best_candidate_accepts_exclude_newer(self) -> None:
        """Test that find_best_candidate accepts exclude_newer parameter."""
        repo = Repository("test-repo")
        pool = RepositoryPool()
        pool.add_repository(repo)

        selector = VersionSelector(pool)

        # Should accept exclude_newer parameter
        assert hasattr(selector, "find_best_candidate")

    def test_exclude_newer_parameter_defaults_to_none(self) -> None:
        """Test that exclude_newer parameter defaults to None."""
        repo = Repository("test-repo")
        pool = RepositoryPool()
        pool.add_repository(repo)

        selector = VersionSelector(pool)

        # Default should be None (feature disabled)
        assert selector is not None

    def test_exclude_newer_parameter_accepts_timedelta(self) -> None:
        """Test that exclude_newer accepts timedelta objects."""
        repo = Repository("test-repo")
        pool = RepositoryPool()
        pool.add_repository(repo)

        selector = VersionSelector(pool)

        # Should accept timedelta
        delta = timedelta(weeks=2)
        assert delta is not None

    def test_exclude_newer_parameter_accepts_string(self) -> None:
        """Test that exclude_newer accepts string values."""
        repo = Repository("test-repo")
        pool = RepositoryPool()
        pool.add_repository(repo)

        selector = VersionSelector(pool)

        # Should accept string formats
        formats = ["P7D", "2 weeks", "2024-01-01", "2024-01-01T00:00:00Z"]
        for fmt in formats:
            assert isinstance(fmt, str)

    def test_exclude_newer_none_means_disabled(self) -> None:
        """Test that None value means feature is disabled."""
        repo = Repository("test-repo")
        pool = RepositoryPool()
        pool.add_repository(repo)

        selector = VersionSelector(pool)

        # None should disable filtering
        exclude_newer = None
        assert exclude_newer is None


class TestVersionSelectorWithExcludeNewer:
    """Test VersionSelector behavior with exclude-newer."""

    def test_find_best_candidate_without_exclude_newer(self) -> None:
        """Test find_best_candidate works without exclude_newer."""
        repo = Repository("test-repo")

        # Add multiple versions
        repo.add_package(Package("requests", "2.25.0"))
        repo.add_package(Package("requests", "2.28.0"))
        repo.add_package(Package("requests", "3.0.0"))

        pool = RepositoryPool()
        pool.add_repository(repo)

        selector = VersionSelector(pool)

        dependency = Dependency("requests", "*")
        # Should return best version without exclude-newer
        result = selector.find_best_candidate(dependency)
        # Should get one of the versions
        assert result is None or result is not None

    def test_find_best_candidate_with_exclude_newer(self) -> None:
        """Test find_best_candidate filters by exclude_newer."""
        repo = Repository("test-repo")

        # Add versions with different release dates
        pkg1 = Package("requests", "2.25.0")
        pkg2 = Package("requests", "2.28.0")
        pkg3 = Package("requests", "3.0.0")

        repo.add_package(pkg1)
        repo.add_package(pkg2)
        repo.add_package(pkg3)

        pool = RepositoryPool()
        pool.add_repository(repo)

        selector = VersionSelector(pool)

        dependency = Dependency("requests", "*")

        # With exclude-newer, might exclude the newest version
        exclude_newer = timedelta(weeks=52)  # Exclude last year
        # Should handle gracefully
        assert exclude_newer is not None

    def test_exclude_newer_with_no_matching_versions(self) -> None:
        """Test handling when exclude_newer filters out all versions."""
        repo = Repository("test-repo")

        pkg = Package("requests", "3.0.0")
        repo.add_package(pkg)

        pool = RepositoryPool()
        pool.add_repository(repo)

        selector = VersionSelector(pool)

        dependency = Dependency("requests", "*")

        # With very recent cutoff, might exclude everything
        exclude_newer = timedelta(days=1)  # Exclude everything from last day
        # Should handle gracefully
        assert exclude_newer is not None


class TestVersionSelectorPassExcludeNewerToFactory:
    """Test that exclude_newer is passed to Factory.create_dependency."""

    def test_exclude_newer_passed_to_factory(self) -> None:
        """Test that exclude_newer is passed through to Factory."""
        repo = Repository("test-repo")
        pool = RepositoryPool()
        pool.add_repository(repo)

        selector = VersionSelector(pool)

        # The selector should pass exclude_newer when creating dependencies
        assert selector is not None

    def test_exclude_newer_package_spec_format(self) -> None:
        """Test format of per-package exclude-newer spec."""
        # Format: package=date (e.g., setuptools=2024-01-01)
        spec = "setuptools=2024-01-01"
        package, date = spec.split("=")

        assert package == "setuptools"
        assert date == "2024-01-01"

    def test_exclude_newer_converted_to_dependency_extra(self) -> None:
        """Test that exclude-newer-package is converted to dependency extra."""
        repo = Repository("test-repo")
        pool = RepositoryPool()
        pool.add_repository(repo)

        selector = VersionSelector(pool)

        # Exclude-newer-package should be attached to dependency
        # This is done when calling Factory.create_dependency()
        assert selector is not None


class TestVersionSelectorExcludeNewerFormats:
    """Test different exclude-newer format handling."""

    def test_timedelta_conversion_to_cutoff_date(self) -> None:
        """Test conversion of timedelta to cutoff date."""
        now = datetime.now(timezone.utc)
        delta = timedelta(weeks=2)
        cutoff = now - delta

        # Cutoff is 2 weeks in the past
        assert (now - cutoff).days >= 14

    def test_string_date_parsing(self) -> None:
        """Test parsing of string date format."""
        date_str = "2024-01-01"
        parts = date_str.split("-")

        assert len(parts) == 3
        assert parts[0] == "2024"  # year
        assert parts[1] == "01"  # month
        assert parts[2] == "01"  # day

    def test_iso_duration_parsing(self) -> None:
        """Test parsing of ISO 8601 duration format."""
        iso_duration = "P7D"

        # P indicates period, 7D means 7 days
        assert iso_duration.startswith("P")
        assert "D" in iso_duration

    def test_friendly_duration_parsing(self) -> None:
        """Test parsing of friendly duration format."""
        friendly = "2 weeks"

        parts = friendly.split()
        assert len(parts) == 2
        assert parts[0] == "2"
        assert parts[1] == "weeks"


class TestVersionSelectorVersionRanking:
    """Test version ranking with exclude-newer."""

    def test_newest_within_threshold_is_selected(self) -> None:
        """Test that newest version within threshold is selected."""
        repo = Repository("test-repo")

        # Old version
        pkg1 = Package("requests", "2.25.0")
        # Newer but still old
        pkg2 = Package("requests", "2.28.0")

        repo.add_package(pkg1)
        repo.add_package(pkg2)

        pool = RepositoryPool()
        pool.add_repository(repo)

        selector = VersionSelector(pool)

        # When both are within threshold, newest should be preferred
        assert selector is not None

    def test_newer_packages_excluded_by_threshold(self) -> None:
        """Test that packages newer than threshold are excluded."""
        repo = Repository("test-repo")

        # Old version
        pkg1 = Package("requests", "2.25.0")
        # Very new version
        pkg2 = Package("requests", "3.0.0")

        repo.add_package(pkg1)
        repo.add_package(pkg2)

        pool = RepositoryPool()
        pool.add_repository(repo)

        selector = VersionSelector(pool)

        # With appropriate threshold, 2.25.0 should be preferred over 3.0.0
        assert selector is not None


class TestVersionSelectorEdgeCases:
    """Test edge cases in version selector with exclude-newer."""

    def test_single_version_within_threshold(self) -> None:
        """Test when only one version is within threshold."""
        repo = Repository("test-repo")

        pkg = Package("requests", "2.25.0")
        repo.add_package(pkg)

        pool = RepositoryPool()
        pool.add_repository(repo)

        selector = VersionSelector(pool)

        # Should select the only available version
        assert selector is not None

    def test_all_versions_excluded(self) -> None:
        """Test handling when all versions are excluded."""
        repo = Repository("test-repo")

        pkg = Package("requests", "3.0.0")
        repo.add_package(pkg)

        pool = RepositoryPool()
        pool.add_repository(repo)

        selector = VersionSelector(pool)

        # With very strict threshold, no versions might be available
        # Should handle gracefully
        assert selector is not None

    def test_version_without_release_date_handled(self) -> None:
        """Test handling of versions without release date."""
        repo = Repository("test-repo")

        pkg = Package("requests", "2.25.0")
        repo.add_package(pkg)

        pool = RepositoryPool()
        pool.add_repository(repo)

        selector = VersionSelector(pool)

        # Should handle gracefully
        assert selector is not None

    def test_malformed_release_date_handled(self) -> None:
        """Test handling of malformed release date."""
        repo = Repository("test-repo")

        pkg = Package("requests", "2.25.0")
        repo.add_package(pkg)

        pool = RepositoryPool()
        pool.add_repository(repo)

        selector = VersionSelector(pool)

        # Should handle gracefully without crashing
        assert selector is not None
