"""Tests for output formatters."""
import unittest
from unittest.mock import MagicMock, patch
from datetime import datetime


class TestComparisonTerminalFormatter(unittest.TestCase):
    """Test ComparisonTerminalFormatter."""

    def setUp(self):
        """Set up test fixtures."""
        self.metrics1 = {
            'repo_info': {
                'name': 'repo1', 'full_name': 'owner/repo1', 'description': 'Test repo 1',
                'stars': 100, 'forks': 20, 'watchers': 50,
                'created_at': datetime(2020, 1, 1), 'updated_at': datetime(2024, 1, 1),
                'stars_forks_ratio': 5.0
            },
            'commits': {'last_commit_date': datetime(2024, 12, 20), 'commit_frequency': 1.5, 'commits_last_6_months': 100},
            'issues': {'open_issues': 5, 'avg_open_issue_age_days': 30, 'open_closed_ratio': 0.2},
            'pull_requests': {'open_pull_requests': 2, 'merge_rate': 0.8, 'merged_pull_requests': 50},
            'contributors': {'total_contributors': 10, 'top_contributor_percentage': 40},
            'releases': {'days_since_last_release': 30, 'total_releases': 5, 'last_release_date': datetime(2024, 11, 27)},
            'ci_cd': {'has_ci_cd': True},
            'documentation': {'has_readme': True, 'has_license': True, 'has_contributing': False, 'has_examples': False}
        }
        self.score1 = {
            'overall_score': 85.0,
            'interpretation': 'Excellent',
            'description': 'Very healthy',
            'profile_name': 'general',
            'profile_description': 'General profile',
            'metric_scores': {
                'last_commit': {'raw_score': 90.0, 'weight': 0.15},
                'commit_frequency': {'raw_score': 80.0, 'weight': 0.10},
                'issues': {'raw_score': 85.0, 'weight': 0.10},
                'pull_requests': {'raw_score': 80.0, 'weight': 0.10},
                'contributors': {'raw_score': 75.0, 'weight': 0.10},
                'releases': {'raw_score': 90.0, 'weight': 0.10},
                'stars_forks': {'raw_score': 75.0, 'weight': 0.05},
                'ci_cd': {'raw_score': 100.0, 'weight': 0.15},
                'documentation': {'raw_score': 70.0, 'weight': 0.15},
            }
        }
        self.metrics2 = {
            'repo_info': {
                'name': 'repo2', 'full_name': 'owner/repo2', 'description': 'Test repo 2',
                'stars': 50, 'forks': 10, 'watchers': 25,
                'created_at': datetime(2021, 1, 1), 'updated_at': datetime(2024, 1, 1),
                'stars_forks_ratio': 5.0
            },
            'commits': {'last_commit_date': datetime(2024, 10, 1), 'commit_frequency': 0.5, 'commits_last_6_months': 30},
            'issues': {'open_issues': 20, 'avg_open_issue_age_days': 90, 'open_closed_ratio': 0.5},
            'pull_requests': {'open_pull_requests': 10, 'merge_rate': 0.5, 'merged_pull_requests': 20},
            'contributors': {'total_contributors': 3, 'top_contributor_percentage': 80},
            'releases': {'days_since_last_release': 120, 'total_releases': 2, 'last_release_date': datetime(2024, 8, 29)},
            'ci_cd': {'has_ci_cd': False},
            'documentation': {'has_readme': True, 'has_license': False, 'has_contributing': False, 'has_examples': False}
        }
        self.score2 = {
            'overall_score': 55.0,
            'interpretation': 'Fair',
            'description': 'Needs attention',
            'profile_name': 'general',
            'profile_description': 'General profile',
            'metric_scores': {
                'last_commit': {'raw_score': 50.0, 'weight': 0.15},
                'commit_frequency': {'raw_score': 40.0, 'weight': 0.10},
                'issues': {'raw_score': 45.0, 'weight': 0.10},
                'pull_requests': {'raw_score': 50.0, 'weight': 0.10},
                'contributors': {'raw_score': 35.0, 'weight': 0.10},
                'releases': {'raw_score': 40.0, 'weight': 0.10},
                'stars_forks': {'raw_score': 75.0, 'weight': 0.05},
                'ci_cd': {'raw_score': 0.0, 'weight': 0.15},
                'documentation': {'raw_score': 30.0, 'weight': 0.15},
            }
        }

    def test_comparison_formatter_exists(self):
        """Test that ComparisonTerminalFormatter can be imported."""
        from gh_health.formatters.terminal import ComparisonTerminalFormatter
        formatter = ComparisonTerminalFormatter()
        self.assertIsNotNone(formatter)

    def test_display_table_format(self):
        """Test that display works with table format."""
        from gh_health.formatters.terminal import ComparisonTerminalFormatter
        formatter = ComparisonTerminalFormatter()
        # Should not raise
        formatter.display(
            'owner', 'repo1', self.metrics1, self.score1,
            'owner', 'repo2', self.metrics2, self.score2,
            format_type='table'
        )

    def test_display_panels_format(self):
        """Test that display works with panels format."""
        from gh_health.formatters.terminal import ComparisonTerminalFormatter
        formatter = ComparisonTerminalFormatter()
        # Should not raise
        formatter.display(
            'owner', 'repo1', self.metrics1, self.score1,
            'owner', 'repo2', self.metrics2, self.score2,
            format_type='panels'
        )

    def test_display_diff_format(self):
        """Test that display works with diff format."""
        from gh_health.formatters.terminal import ComparisonTerminalFormatter
        formatter = ComparisonTerminalFormatter()
        # Should not raise
        formatter.display(
            'owner', 'repo1', self.metrics1, self.score1,
            'owner', 'repo2', self.metrics2, self.score2,
            format_type='diff'
        )


class TestMarkdownComparison(unittest.TestCase):
    """Test MarkdownFormatter comparison output."""

    def setUp(self):
        """Set up test fixtures - same as TestComparisonTerminalFormatter."""
        self.metrics1 = {
            'repo_info': {
                'name': 'repo1', 'full_name': 'owner/repo1', 'description': 'Test repo 1',
                'stars': 100, 'forks': 20, 'watchers': 50,
                'created_at': datetime(2020, 1, 1), 'updated_at': datetime(2024, 1, 1),
                'stars_forks_ratio': 5.0
            },
            'commits': {'last_commit_date': datetime(2024, 12, 20), 'commit_frequency': 1.5, 'commits_last_6_months': 100},
            'issues': {'open_issues': 5, 'avg_open_issue_age_days': 30, 'open_closed_ratio': 0.2},
            'pull_requests': {'open_pull_requests': 2, 'merge_rate': 0.8, 'merged_pull_requests': 50},
            'contributors': {'total_contributors': 10, 'top_contributor_percentage': 40},
            'releases': {'days_since_last_release': 30, 'total_releases': 5, 'last_release_date': datetime(2024, 11, 27)},
            'ci_cd': {'has_ci_cd': True},
            'documentation': {'has_readme': True, 'has_license': True, 'has_contributing': False, 'has_examples': False}
        }
        self.score1 = {
            'overall_score': 85.0, 'interpretation': 'Excellent', 'description': 'Very healthy',
            'profile_name': 'general', 'profile_description': 'General profile',
            'metric_scores': {
                'last_commit': {'raw_score': 90.0, 'weight': 0.15},
                'commit_frequency': {'raw_score': 80.0, 'weight': 0.10},
                'issues': {'raw_score': 85.0, 'weight': 0.10},
                'pull_requests': {'raw_score': 80.0, 'weight': 0.10},
                'contributors': {'raw_score': 75.0, 'weight': 0.10},
                'releases': {'raw_score': 90.0, 'weight': 0.10},
                'stars_forks': {'raw_score': 75.0, 'weight': 0.05},
                'ci_cd': {'raw_score': 100.0, 'weight': 0.15},
                'documentation': {'raw_score': 70.0, 'weight': 0.15},
            }
        }
        self.metrics2 = {
            'repo_info': {
                'name': 'repo2', 'full_name': 'owner/repo2', 'description': 'Test repo 2',
                'stars': 50, 'forks': 10, 'watchers': 25,
                'created_at': datetime(2021, 1, 1), 'updated_at': datetime(2024, 1, 1),
                'stars_forks_ratio': 5.0
            },
            'commits': {'last_commit_date': datetime(2024, 10, 1), 'commit_frequency': 0.5, 'commits_last_6_months': 30},
            'issues': {'open_issues': 20, 'avg_open_issue_age_days': 90, 'open_closed_ratio': 0.5},
            'pull_requests': {'open_pull_requests': 10, 'merge_rate': 0.5, 'merged_pull_requests': 20},
            'contributors': {'total_contributors': 3, 'top_contributor_percentage': 80},
            'releases': {'days_since_last_release': 120, 'total_releases': 2, 'last_release_date': datetime(2024, 8, 29)},
            'ci_cd': {'has_ci_cd': False},
            'documentation': {'has_readme': True, 'has_license': False, 'has_contributing': False, 'has_examples': False}
        }
        self.score2 = {
            'overall_score': 55.0, 'interpretation': 'Fair', 'description': 'Needs attention',
            'profile_name': 'general', 'profile_description': 'General profile',
            'metric_scores': {
                'last_commit': {'raw_score': 50.0, 'weight': 0.15},
                'commit_frequency': {'raw_score': 40.0, 'weight': 0.10},
                'issues': {'raw_score': 45.0, 'weight': 0.10},
                'pull_requests': {'raw_score': 50.0, 'weight': 0.10},
                'contributors': {'raw_score': 35.0, 'weight': 0.10},
                'releases': {'raw_score': 40.0, 'weight': 0.10},
                'stars_forks': {'raw_score': 75.0, 'weight': 0.05},
                'ci_cd': {'raw_score': 0.0, 'weight': 0.15},
                'documentation': {'raw_score': 30.0, 'weight': 0.15},
            }
        }

    def test_generate_comparison_returns_string(self):
        """Test that generate_comparison returns a string."""
        from gh_health.formatters.markdown import MarkdownFormatter
        formatter = MarkdownFormatter()
        result = formatter.generate_comparison(
            'owner', 'repo1', self.metrics1, self.score1,
            'owner', 'repo2', self.metrics2, self.score2
        )
        self.assertIsInstance(result, str)

    def test_generate_comparison_contains_both_repos(self):
        """Test that output contains both repo names."""
        from gh_health.formatters.markdown import MarkdownFormatter
        formatter = MarkdownFormatter()
        result = formatter.generate_comparison(
            'owner', 'repo1', self.metrics1, self.score1,
            'owner', 'repo2', self.metrics2, self.score2
        )
        self.assertIn('owner/repo1', result)
        self.assertIn('owner/repo2', result)

    def test_generate_comparison_contains_scores(self):
        """Test that output contains overall scores."""
        from gh_health.formatters.markdown import MarkdownFormatter
        formatter = MarkdownFormatter()
        result = formatter.generate_comparison(
            'owner', 'repo1', self.metrics1, self.score1,
            'owner', 'repo2', self.metrics2, self.score2
        )
        self.assertIn('85.0', result)
        self.assertIn('55.0', result)


if __name__ == '__main__':
    unittest.main()
