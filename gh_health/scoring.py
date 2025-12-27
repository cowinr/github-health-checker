"""
Health Scoring System

Calculates repository health scores based on configurable profiles.
"""
import yaml
from pathlib import Path
from datetime import datetime


class HealthScorer:
    """Calculates health scores based on metrics and configurable profiles."""

    def __init__(self, profile_path):
        """
        Initialize the health scorer.

        Args:
            profile_path: Path to YAML profile configuration file
        """
        self.profile_path = Path(profile_path)
        self.profile = self._load_profile()

    def _load_profile(self):
        """Load and validate the scoring profile."""
        with open(self.profile_path) as f:
            profile = yaml.safe_load(f)

        required_keys = ['name', 'description', 'metrics']
        for key in required_keys:
            if key not in profile:
                raise ValueError(f"Profile missing required key: {key}")

        return profile

    def _score_last_commit(self, metrics):
        """Score based on recency of last commit."""
        last_commit = metrics['commits'].get('last_commit_date')
        if not last_commit:
            return 0.0

        days_since = (datetime.now() - last_commit).days

        # Get thresholds from profile
        thresholds = self.profile['metrics']['last_commit']['thresholds']
        excellent = thresholds['excellent_days']
        good = thresholds['good_days']
        fair = thresholds['fair_days']
        poor = thresholds['poor_days']

        if days_since <= excellent:
            return 100.0
        elif days_since <= good:
            # Linear interpolation between 100 and 75
            return 100 - ((days_since - excellent) / (good - excellent)) * 25
        elif days_since <= fair:
            # Linear interpolation between 75 and 50
            return 75 - ((days_since - good) / (fair - good)) * 25
        elif days_since <= poor:
            # Linear interpolation between 50 and 25
            return 50 - ((days_since - fair) / (poor - fair)) * 25
        else:
            # Very old, asymptotic approach to 0
            return max(0, 25 - (days_since - poor) / 30)

    def _score_commit_frequency(self, metrics):
        """Score based on commit frequency."""
        frequency = metrics['commits'].get('commit_frequency', 0)

        thresholds = self.profile['metrics']['commit_frequency']['thresholds']
        excellent = thresholds['excellent_per_day']
        good = thresholds['good_per_day']
        fair = thresholds['fair_per_day']

        if frequency >= excellent:
            return 100.0
        elif frequency >= good:
            return 75 + ((frequency - good) / (excellent - good)) * 25
        elif frequency >= fair:
            return 50 + ((frequency - fair) / (good - fair)) * 25
        else:
            return min(50, (frequency / fair) * 50)

    def _score_issues(self, metrics):
        """Score based on issue management."""
        open_closed_ratio = metrics['issues'].get('open_closed_ratio', 1.0)
        avg_age = metrics['issues'].get('avg_open_issue_age_days', 0)

        # Lower ratio is better (fewer open issues relative to closed)
        thresholds = self.profile['metrics']['issues']['thresholds']

        # Score open/closed ratio (lower is better)
        if open_closed_ratio <= 0.2:
            ratio_score = 100.0
        elif open_closed_ratio <= 0.4:
            ratio_score = 75.0
        elif open_closed_ratio <= 0.6:
            ratio_score = 50.0
        else:
            ratio_score = max(0, 50 - (open_closed_ratio - 0.6) * 50)

        # Score average age (lower is better)
        if avg_age <= thresholds['excellent_age_days']:
            age_score = 100.0
        elif avg_age <= thresholds['good_age_days']:
            age_score = 75.0
        elif avg_age <= thresholds['fair_age_days']:
            age_score = 50.0
        else:
            age_score = max(0, 50 - (avg_age - thresholds['fair_age_days']) / 10)

        # Combine scores
        return (ratio_score + age_score) / 2

    def _score_pull_requests(self, metrics):
        """Score based on pull request activity."""
        merge_rate = metrics['pull_requests'].get('merge_rate', 0)

        # Higher merge rate is better
        if merge_rate >= 0.8:
            return 100.0
        elif merge_rate >= 0.6:
            return 75.0
        elif merge_rate >= 0.4:
            return 50.0
        else:
            return merge_rate * 100

    def _score_contributors(self, metrics):
        """Score based on contributor diversity."""
        total = metrics['contributors'].get('total_contributors', 0)
        top_percentage = metrics['contributors'].get('top_contributor_percentage', 100)

        # More contributors is better
        if total >= 20:
            contributor_score = 100.0
        elif total >= 10:
            contributor_score = 75.0
        elif total >= 5:
            contributor_score = 50.0
        elif total >= 2:
            contributor_score = 25.0
        else:
            contributor_score = 10.0

        # Lower top contributor percentage is better (more distributed)
        if top_percentage <= 30:
            distribution_score = 100.0
        elif top_percentage <= 50:
            distribution_score = 75.0
        elif top_percentage <= 70:
            distribution_score = 50.0
        else:
            distribution_score = 25.0

        return (contributor_score + distribution_score) / 2

    def _score_releases(self, metrics):
        """Score based on release activity."""
        days_since = metrics['releases'].get('days_since_last_release')

        if days_since is None:
            return 0.0

        thresholds = self.profile['metrics']['releases']['thresholds']
        excellent = thresholds['excellent_days']
        good = thresholds['good_days']
        fair = thresholds['fair_days']

        if days_since <= excellent:
            return 100.0
        elif days_since <= good:
            return 75.0
        elif days_since <= fair:
            return 50.0
        else:
            return max(0, 50 - (days_since - fair) / 10)

    def _score_stars_forks(self, metrics):
        """Score based on stars/forks ratio."""
        ratio = metrics['repo_info'].get('stars_forks_ratio', 0)

        # Higher ratio generally indicates quality
        if ratio >= 10:
            return 100.0
        elif ratio >= 5:
            return 75.0
        elif ratio >= 2:
            return 50.0
        else:
            return min(50, ratio * 25)

    def _score_ci_cd(self, metrics):
        """Score based on CI/CD presence."""
        has_ci = metrics['ci_cd'].get('has_ci_cd', False)
        return 100.0 if has_ci else 0.0

    def _score_documentation(self, metrics):
        """Score based on documentation quality."""
        doc = metrics['documentation']
        score = 0.0

        # README presence and length
        if doc.get('has_readme'):
            score += 30.0
            readme_len = doc.get('readme_length', 0)
            if readme_len >= 5000:
                score += 20.0
            elif readme_len >= 2000:
                score += 10.0
            elif readme_len >= 500:
                score += 5.0

        # CONTRIBUTING guide
        if doc.get('has_contributing'):
            score += 15.0

        # LICENSE
        if doc.get('has_license'):
            score += 20.0

        # Examples
        if doc.get('has_examples'):
            score += 15.0

        return min(100.0, score)

    def calculate_health_score(self, metrics):
        """
        Calculate overall health score based on all metrics.

        Args:
            metrics: Dictionary of collected metrics

        Returns:
            Dictionary with overall score, individual scores, and interpretation
        """
        # Calculate individual metric scores
        metric_scores = {
            'last_commit': self._score_last_commit(metrics),
            'commit_frequency': self._score_commit_frequency(metrics),
            'issues': self._score_issues(metrics),
            'pull_requests': self._score_pull_requests(metrics),
            'contributors': self._score_contributors(metrics),
            'releases': self._score_releases(metrics),
            'stars_forks': self._score_stars_forks(metrics),
            'ci_cd': self._score_ci_cd(metrics),
            'documentation': self._score_documentation(metrics),
        }

        # Get weights from profile
        weights = self.profile['metrics']

        # Calculate weighted score
        total_score = 0.0
        total_weight = 0.0

        weighted_scores = {}
        for metric_name, score in metric_scores.items():
            weight = weights.get(metric_name, {}).get('weight', 0)
            weighted_scores[metric_name] = {
                'raw_score': score,
                'weight': weight,
                'weighted_score': score * weight
            }
            total_score += score * weight
            total_weight += weight

        # Normalize to 0-100
        if total_weight > 0:
            overall_score = total_score / total_weight
        else:
            overall_score = 0.0

        # Determine interpretation
        if overall_score >= 80:
            interpretation = 'Excellent'
            description = 'Very healthy and actively maintained repository'
        elif overall_score >= 60:
            interpretation = 'Good'
            description = 'Healthy repository with active maintenance'
        elif overall_score >= 40:
            interpretation = 'Fair'
            description = 'Moderately maintained, may have some concerns'
        elif overall_score >= 20:
            interpretation = 'Poor'
            description = 'Maintenance concerns, investigate carefully'
        else:
            interpretation = 'Abandoned'
            description = 'Appears unmaintained or abandoned'

        return {
            'overall_score': overall_score,
            'interpretation': interpretation,
            'description': description,
            'profile_name': self.profile['name'],
            'profile_description': self.profile['description'],
            'metric_scores': weighted_scores
        }
