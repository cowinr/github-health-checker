"""
GitHub Metrics Collector

Collects repository health metrics from the GitHub API.
"""
import requests
from datetime import datetime, timedelta
from pathlib import Path
import time


class GitHubAPIError(Exception):
    """Exception raised for GitHub API errors."""
    pass


class GitHubMetricsCollector:
    """Collects metrics from GitHub API for repository health analysis."""

    BASE_URL = "https://api.github.com"

    def __init__(self, owner, repo, token=None):
        """
        Initialize the metrics collector.

        Args:
            owner: Repository owner
            repo: Repository name
            token: Optional GitHub personal access token for higher rate limits
        """
        self.owner = owner
        self.repo = repo
        self.token = token
        self.session = requests.Session()

        if token:
            self.session.headers.update({'Authorization': f'token {token}'})

        self.session.headers.update({
            'Accept': 'application/vnd.github.v3+json',
            'User-Agent': 'GitHub-Health-Checker/1.0'
        })

    def _get(self, endpoint, params=None):
        """
        Make a GET request to the GitHub API.

        Args:
            endpoint: API endpoint (without base URL)
            params: Optional query parameters

        Returns:
            Response JSON data

        Raises:
            GitHubAPIError: If the request fails
        """
        url = f"{self.BASE_URL}{endpoint}"
        response = self.session.get(url, params=params)

        # Check rate limits
        if response.status_code == 403 and 'rate limit' in response.text.lower():
            reset_time = int(response.headers.get('X-RateLimit-Reset', 0))
            reset_dt = datetime.fromtimestamp(reset_time)
            raise GitHubAPIError(
                f"GitHub API rate limit exceeded. Resets at {reset_dt}. "
                f"Consider using a personal access token with --token or GITHUB_TOKEN env var."
            )

        if response.status_code == 404:
            raise GitHubAPIError(f"Repository {self.owner}/{self.repo} not found or is not public")

        if not response.ok:
            raise GitHubAPIError(
                f"GitHub API error: {response.status_code} - {response.text[:200]}"
            )

        return response.json()

    def _get_paginated(self, endpoint, params=None, max_pages=10):
        """
        Get paginated results from GitHub API.

        Args:
            endpoint: API endpoint
            params: Optional query parameters
            max_pages: Maximum number of pages to fetch

        Returns:
            List of all items from all pages
        """
        if params is None:
            params = {}

        params['per_page'] = 100
        items = []
        page = 1

        while page <= max_pages:
            params['page'] = page
            data = self._get(endpoint, params)

            if not data:
                break

            if isinstance(data, list):
                items.extend(data)
                if len(data) < 100:
                    break
            else:
                items.append(data)
                break

            page += 1

        return items

    def get_repository_info(self):
        """Get basic repository information."""
        return self._get(f"/repos/{self.owner}/{self.repo}")

    def get_commit_activity(self):
        """Get commit activity metrics."""
        six_months_ago = datetime.now() - timedelta(days=180)
        since_date = six_months_ago.isoformat()

        commits = self._get_paginated(
            f"/repos/{self.owner}/{self.repo}/commits",
            params={'since': since_date},
            max_pages=5  # Last 500 commits max
        )

        if not commits:
            return {
                'last_commit_date': None,
                'commits_last_6_months': 0,
                'commit_frequency': 0.0
            }

        # Parse commit dates
        commit_dates = []
        for commit in commits:
            if 'commit' in commit and 'author' in commit['commit']:
                date_str = commit['commit']['author']['date']
                commit_dates.append(datetime.strptime(date_str, '%Y-%m-%dT%H:%M:%SZ'))

        if commit_dates:
            last_commit = max(commit_dates)
            days_since_first = (datetime.now() - min(commit_dates)).days
            frequency = len(commit_dates) / max(days_since_first, 1) if days_since_first > 0 else 0
        else:
            last_commit = None
            frequency = 0.0

        return {
            'last_commit_date': last_commit,
            'commits_last_6_months': len(commits),
            'commit_frequency': frequency  # commits per day
        }

    def get_issues_metrics(self):
        """Get issues metrics."""
        # Get open issues
        open_issues = self._get_paginated(
            f"/repos/{self.owner}/{self.repo}/issues",
            params={'state': 'open'},
            max_pages=3
        )

        # Get closed issues (sample)
        closed_issues = self._get_paginated(
            f"/repos/{self.owner}/{self.repo}/issues",
            params={'state': 'closed'},
            max_pages=3
        )

        # Filter out pull requests (they're included in issues endpoint)
        open_issues = [i for i in open_issues if 'pull_request' not in i]
        closed_issues = [i for i in closed_issues if 'pull_request' not in i]

        # Calculate average age of open issues
        if open_issues:
            total_age = timedelta(0)
            for issue in open_issues:
                created_at = datetime.strptime(issue['created_at'], '%Y-%m-%dT%H:%M:%SZ')
                age = datetime.now() - created_at
                total_age += age
            avg_age_days = total_age.total_seconds() / len(open_issues) / 86400
        else:
            avg_age_days = 0

        total_issues = len(open_issues) + len(closed_issues)
        open_ratio = len(open_issues) / total_issues if total_issues > 0 else 0

        return {
            'open_issues': len(open_issues),
            'closed_issues_sample': len(closed_issues),
            'open_closed_ratio': open_ratio,
            'avg_open_issue_age_days': avg_age_days
        }

    def get_pull_request_metrics(self):
        """Get pull request metrics."""
        # Get open PRs
        open_prs = self._get_paginated(
            f"/repos/{self.owner}/{self.repo}/pulls",
            params={'state': 'open'},
            max_pages=2
        )

        # Get closed/merged PRs
        closed_prs = self._get_paginated(
            f"/repos/{self.owner}/{self.repo}/pulls",
            params={'state': 'closed'},
            max_pages=3
        )

        # Count merged PRs
        merged_prs = [pr for pr in closed_prs if pr.get('merged_at')]

        total_prs = len(open_prs) + len(closed_prs)
        merge_rate = len(merged_prs) / total_prs if total_prs > 0 else 0

        return {
            'open_pull_requests': len(open_prs),
            'closed_pull_requests': len(closed_prs),
            'merged_pull_requests': len(merged_prs),
            'merge_rate': merge_rate
        }

    def get_contributors_metrics(self):
        """Get contributor metrics."""
        contributors = self._get_paginated(
            f"/repos/{self.owner}/{self.repo}/contributors",
            max_pages=5  # Top 500 contributors
        )

        if not contributors:
            return {
                'total_contributors': 0,
                'top_contributor_percentage': 0.0
            }

        total_contributions = sum(c.get('contributions', 0) for c in contributors)
        top_contributor_contributions = contributors[0].get('contributions', 0) if contributors else 0

        top_percentage = (
            top_contributor_contributions / total_contributions * 100
            if total_contributions > 0 else 0
        )

        return {
            'total_contributors': len(contributors),
            'top_contributor_percentage': top_percentage
        }

    def get_release_metrics(self):
        """Get release metrics."""
        releases = self._get_paginated(
            f"/repos/{self.owner}/{self.repo}/releases",
            max_pages=2
        )

        if not releases:
            return {
                'total_releases': 0,
                'last_release_date': None,
                'days_since_last_release': None
            }

        # Get the most recent release
        release_dates = []
        for release in releases:
            published_at = release.get('published_at')
            if published_at:
                release_dates.append(
                    datetime.strptime(published_at, '%Y-%m-%dT%H:%M:%SZ')
                )

        if release_dates:
            last_release = max(release_dates)
            days_since = (datetime.now() - last_release).days
        else:
            last_release = None
            days_since = None

        return {
            'total_releases': len(releases),
            'last_release_date': last_release,
            'days_since_last_release': days_since
        }

    def check_ci_cd_presence(self):
        """Check for CI/CD configuration files."""
        ci_paths = [
            '.github/workflows',
            '.gitlab-ci.yml',
            '.travis.yml',
            'circle.yml',
            '.circleci/config.yml',
            'Jenkinsfile',
            'azure-pipelines.yml'
        ]

        has_ci = False
        for path in ci_paths:
            try:
                self._get(f"/repos/{self.owner}/{self.repo}/contents/{path}")
                has_ci = True
                break
            except GitHubAPIError:
                continue

        return {'has_ci_cd': has_ci}

    def check_documentation_quality(self):
        """Check documentation quality indicators."""
        indicators = {
            'has_readme': False,
            'readme_length': 0,
            'has_contributing': False,
            'has_license': False,
            'has_wiki': False,
            'has_examples': False
        }

        # Check README
        try:
            readme = self._get(f"/repos/{self.owner}/{self.repo}/readme")
            indicators['has_readme'] = True
            indicators['readme_length'] = readme.get('size', 0)
        except GitHubAPIError:
            pass

        # Check CONTRIBUTING
        try:
            self._get(f"/repos/{self.owner}/{self.repo}/contents/CONTRIBUTING.md")
            indicators['has_contributing'] = True
        except GitHubAPIError:
            pass

        # Check LICENSE
        try:
            self._get(f"/repos/{self.owner}/{self.repo}/license")
            indicators['has_license'] = True
        except GitHubAPIError:
            pass

        # Check for wiki (from repo info)
        repo_info = self.get_repository_info()
        indicators['has_wiki'] = repo_info.get('has_wiki', False)

        # Check for examples directory
        try:
            self._get(f"/repos/{self.owner}/{self.repo}/contents/examples")
            indicators['has_examples'] = True
        except GitHubAPIError:
            pass

        return indicators

    def collect_all_metrics(self):
        """Collect all repository health metrics."""
        print("  Fetching repository information...")
        repo_info = self.get_repository_info()

        print("  Analysing commit activity...")
        commit_metrics = self.get_commit_activity()

        print("  Checking issue statistics...")
        issue_metrics = self.get_issues_metrics()

        print("  Reviewing pull requests...")
        pr_metrics = self.get_pull_request_metrics()

        print("  Examining contributors...")
        contributor_metrics = self.get_contributors_metrics()

        print("  Checking releases...")
        release_metrics = self.get_release_metrics()

        print("  Looking for CI/CD configuration...")
        ci_metrics = self.check_ci_cd_presence()

        print("  Evaluating documentation...")
        doc_metrics = self.check_documentation_quality()

        # Combine all metrics
        all_metrics = {
            'repo_info': {
                'name': repo_info['name'],
                'full_name': repo_info['full_name'],
                'description': repo_info.get('description', ''),
                'stars': repo_info.get('stargazers_count', 0),
                'forks': repo_info.get('forks_count', 0),
                'watchers': repo_info.get('watchers_count', 0),
                'created_at': datetime.strptime(repo_info['created_at'], '%Y-%m-%dT%H:%M:%SZ'),
                'updated_at': datetime.strptime(repo_info['updated_at'], '%Y-%m-%dT%H:%M:%SZ'),
            },
            'commits': commit_metrics,
            'issues': issue_metrics,
            'pull_requests': pr_metrics,
            'contributors': contributor_metrics,
            'releases': release_metrics,
            'ci_cd': ci_metrics,
            'documentation': doc_metrics,
        }

        # Calculate stars/forks ratio
        forks = all_metrics['repo_info']['forks']
        stars = all_metrics['repo_info']['stars']
        all_metrics['repo_info']['stars_forks_ratio'] = stars / forks if forks > 0 else stars

        return all_metrics
