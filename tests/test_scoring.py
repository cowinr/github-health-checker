"""Tests for scoring functionality"""
import unittest
from pathlib import Path
from datetime import datetime, timedelta
from gh_health.scoring import HealthScorer


class TestScoring(unittest.TestCase):
    """Test scoring system."""

    def setUp(self):
        """Set up test fixtures."""
        # Use the general profile for testing
        profile_path = Path(__file__).parent.parent / "profiles" / "general.yaml"
        self.scorer = HealthScorer(profile_path)

    def test_load_profile(self):
        """Test profile loading."""
        self.assertEqual(self.scorer.profile['name'], 'General')
        self.assertIn('metrics', self.scorer.profile)

    def test_score_last_commit_recent(self):
        """Test scoring of recent commit."""
        metrics = {
            'commits': {
                'last_commit_date': datetime.now() - timedelta(days=1)
            }
        }
        score = self.scorer._score_last_commit(metrics)
        self.assertGreater(score, 90)  # Should be excellent

    def test_score_last_commit_old(self):
        """Test scoring of old commit."""
        metrics = {
            'commits': {
                'last_commit_date': datetime.now() - timedelta(days=365)
            }
        }
        score = self.scorer._score_last_commit(metrics)
        self.assertLess(score, 30)  # Should be poor

    def test_score_last_commit_none(self):
        """Test scoring when no commit data."""
        metrics = {
            'commits': {
                'last_commit_date': None
            }
        }
        score = self.scorer._score_last_commit(metrics)
        self.assertEqual(score, 0.0)

    def test_score_commit_frequency_high(self):
        """Test scoring of high commit frequency."""
        metrics = {
            'commits': {
                'commit_frequency': 2.0  # 2 commits per day
            }
        }
        score = self.scorer._score_commit_frequency(metrics)
        self.assertGreater(score, 90)

    def test_score_commit_frequency_low(self):
        """Test scoring of low commit frequency."""
        metrics = {
            'commits': {
                'commit_frequency': 0.01  # Very low frequency
            }
        }
        score = self.scorer._score_commit_frequency(metrics)
        self.assertLess(score, 30)

    def test_score_ci_cd_present(self):
        """Test CI/CD scoring when present."""
        metrics = {
            'ci_cd': {
                'has_ci_cd': True
            }
        }
        score = self.scorer._score_ci_cd(metrics)
        self.assertEqual(score, 100.0)

    def test_score_ci_cd_absent(self):
        """Test CI/CD scoring when absent."""
        metrics = {
            'ci_cd': {
                'has_ci_cd': False
            }
        }
        score = self.scorer._score_ci_cd(metrics)
        self.assertEqual(score, 0.0)

    def test_calculate_health_score(self):
        """Test overall health score calculation."""
        # Create mock metrics
        metrics = {
            'repo_info': {
                'stars': 1000,
                'forks': 100,
                'stars_forks_ratio': 10.0
            },
            'commits': {
                'last_commit_date': datetime.now() - timedelta(days=2),
                'commit_frequency': 1.5
            },
            'issues': {
                'open_closed_ratio': 0.3,
                'avg_open_issue_age_days': 15
            },
            'pull_requests': {
                'merge_rate': 0.8
            },
            'contributors': {
                'total_contributors': 25,
                'top_contributor_percentage': 30
            },
            'releases': {
                'days_since_last_release': 20
            },
            'ci_cd': {
                'has_ci_cd': True
            },
            'documentation': {
                'has_readme': True,
                'readme_length': 5000,
                'has_license': True,
                'has_contributing': True,
                'has_examples': True
            }
        }

        result = self.scorer.calculate_health_score(metrics)

        self.assertIn('overall_score', result)
        self.assertIn('interpretation', result)
        self.assertIn('metric_scores', result)
        self.assertGreater(result['overall_score'], 0)
        self.assertLessEqual(result['overall_score'], 100)


if __name__ == '__main__':
    unittest.main()
