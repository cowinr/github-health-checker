"""
Markdown Output Formatter

Generates markdown reports for health check results.
"""
from datetime import datetime


class MarkdownFormatter:
    """Generates markdown-formatted health check reports."""

    def _format_date(self, dt):
        """Format a datetime object."""
        if not dt:
            return "N/A"
        return dt.strftime("%Y-%m-%d")

    def _format_days_ago(self, days):
        """Format days ago value."""
        if days is None:
            return "N/A"
        if days == 0:
            return "Today"
        elif days == 1:
            return "Yesterday"
        else:
            return f"{days} days ago"

    def _get_score_emoji(self, score):
        """Get emoji for a score value."""
        if score >= 80:
            return "🟢"
        elif score >= 60:
            return "🟡"
        elif score >= 40:
            return "🟠"
        else:
            return "🔴"

    def generate(self, owner, repo, metrics, score_result):
        """
        Generate markdown report for health check results.

        Args:
            owner: Repository owner
            repo: Repository name
            metrics: Collected metrics
            score_result: Scoring results

        Returns:
            Markdown-formatted string
        """
        lines = []

        # Header
        lines.append(f"# Repository Health Report: {owner}/{repo}")
        lines.append("")
        lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("")

        # Overall score
        overall = score_result['overall_score']
        interpretation = score_result['interpretation']
        description = score_result['description']
        emoji = self._get_score_emoji(overall)

        lines.append("## Overall Health Score")
        lines.append("")
        lines.append(f"### {emoji} {overall:.1f}/100 - {interpretation}")
        lines.append("")
        lines.append(f"*{description}*")
        lines.append("")

        # Profile info
        lines.append(f"**Profile:** {score_result['profile_name']}")
        lines.append(f"*{score_result['profile_description']}*")
        lines.append("")

        # Repository information
        lines.append("## Repository Information")
        lines.append("")
        repo_info = metrics['repo_info']

        lines.append(f"- **Name:** {repo_info['full_name']}")
        if repo_info['description']:
            lines.append(f"- **Description:** {repo_info['description']}")
        lines.append(f"- **Created:** {self._format_date(repo_info['created_at'])}")
        lines.append(f"- **Last Updated:** {self._format_date(repo_info['updated_at'])}")
        lines.append(f"- **Stars:** ⭐ {repo_info['stars']}")
        lines.append(f"- **Forks:** 🍴 {repo_info['forks']}")
        lines.append(f"- **Watchers:** 👀 {repo_info['watchers']}")
        lines.append("")

        # Metrics breakdown
        lines.append("## Metrics Breakdown")
        lines.append("")

        # Create table
        lines.append("| Metric | Score | Weight | Details |")
        lines.append("|--------|-------|--------|---------|")

        metrics_data = [
            (
                'last_commit',
                "Last Commit",
                self._format_days_ago(
                    (datetime.now() - metrics['commits']['last_commit_date']).days
                    if metrics['commits']['last_commit_date'] else None
                )
            ),
            (
                'commit_frequency',
                "Commit Frequency",
                f"{metrics['commits']['commit_frequency']:.2f} commits/day over 6 months"
            ),
            (
                'issues',
                "Issue Management",
                f"{metrics['issues']['open_issues']} open, avg age {metrics['issues']['avg_open_issue_age_days']:.0f} days"
            ),
            (
                'pull_requests',
                "Pull Requests",
                f"{metrics['pull_requests']['merge_rate']:.0%} merge rate, "
                f"{metrics['pull_requests']['open_pull_requests']} open"
            ),
            (
                'contributors',
                "Contributors",
                f"{metrics['contributors']['total_contributors']} total, "
                f"top contributor: {metrics['contributors']['top_contributor_percentage']:.0f}%"
            ),
            (
                'releases',
                "Releases",
                f"{metrics['releases']['total_releases']} total, "
                f"last: {self._format_days_ago(metrics['releases']['days_since_last_release'])}"
            ),
            (
                'stars_forks',
                "Stars/Forks Ratio",
                f"{metrics['repo_info']['stars_forks_ratio']:.1f}"
            ),
            (
                'ci_cd',
                "CI/CD",
                "✓ Present" if metrics['ci_cd']['has_ci_cd'] else "✗ Not found"
            ),
            (
                'documentation',
                "Documentation",
                self._format_doc_details(metrics['documentation'])
            ),
        ]

        for metric_key, metric_name, details in metrics_data:
            score_data = score_result['metric_scores'].get(metric_key, {})
            raw_score = score_data.get('raw_score', 0)
            weight = score_data.get('weight', 0)
            emoji = self._get_score_emoji(raw_score)

            lines.append(
                f"| {metric_name} | {emoji} {raw_score:.1f} | {weight:.0%} | {details} |"
            )

        lines.append("")

        # Detailed metrics
        lines.append("## Detailed Metrics")
        lines.append("")

        # Commit activity
        lines.append("### Commit Activity")
        lines.append("")
        lines.append(f"- **Last Commit:** {self._format_date(metrics['commits']['last_commit_date'])}")
        lines.append(f"- **Commits (last 6 months):** {metrics['commits']['commits_last_6_months']}")
        lines.append(f"- **Commit Frequency:** {metrics['commits']['commit_frequency']:.2f} commits/day")
        lines.append("")

        # Issues
        lines.append("### Issues")
        lines.append("")
        lines.append(f"- **Open Issues:** {metrics['issues']['open_issues']}")
        lines.append(f"- **Average Open Issue Age:** {metrics['issues']['avg_open_issue_age_days']:.0f} days")
        lines.append(f"- **Open/Closed Ratio:** {metrics['issues']['open_closed_ratio']:.2f}")
        lines.append("")

        # Pull requests
        lines.append("### Pull Requests")
        lines.append("")
        lines.append(f"- **Open PRs:** {metrics['pull_requests']['open_pull_requests']}")
        lines.append(f"- **Merged PRs:** {metrics['pull_requests']['merged_pull_requests']}")
        lines.append(f"- **Merge Rate:** {metrics['pull_requests']['merge_rate']:.0%}")
        lines.append("")

        # Contributors
        lines.append("### Contributors")
        lines.append("")
        lines.append(f"- **Total Contributors:** {metrics['contributors']['total_contributors']}")
        lines.append(f"- **Top Contributor Percentage:** {metrics['contributors']['top_contributor_percentage']:.1f}%")
        lines.append("")

        # Releases
        lines.append("### Releases")
        lines.append("")
        lines.append(f"- **Total Releases:** {metrics['releases']['total_releases']}")
        if metrics['releases']['last_release_date']:
            lines.append(f"- **Last Release:** {self._format_date(metrics['releases']['last_release_date'])}")
            lines.append(f"- **Days Since Last Release:** {metrics['releases']['days_since_last_release']}")
        else:
            lines.append("- **Last Release:** No releases found")
        lines.append("")

        # Documentation
        lines.append("### Documentation")
        lines.append("")
        doc = metrics['documentation']
        lines.append(f"- **README:** {'✓' if doc.get('has_readme') else '✗'}")
        if doc.get('has_readme'):
            lines.append(f"  - Length: {doc.get('readme_length', 0)} bytes")
        lines.append(f"- **LICENSE:** {'✓' if doc.get('has_license') else '✗'}")
        lines.append(f"- **CONTRIBUTING.md:** {'✓' if doc.get('has_contributing') else '✗'}")
        lines.append(f"- **Examples Directory:** {'✓' if doc.get('has_examples') else '✗'}")
        lines.append(f"- **Wiki:** {'✓' if doc.get('has_wiki') else '✗'}")
        lines.append("")

        # CI/CD
        lines.append("### CI/CD")
        lines.append("")
        lines.append(f"- **CI/CD Configuration:** {'✓ Found' if metrics['ci_cd']['has_ci_cd'] else '✗ Not found'}")
        lines.append("")

        # Footer
        lines.append("---")
        lines.append("")
        lines.append("*Report generated by [GitHub Health Checker](https://github.com/yourusername/github-health-checker)*")
        lines.append("")

        return "\n".join(lines)

    def _format_doc_details(self, doc):
        """Format documentation details."""
        items = []
        if doc.get('has_readme'):
            items.append("README")
        if doc.get('has_license'):
            items.append("LICENSE")
        if doc.get('has_contributing'):
            items.append("CONTRIBUTING")
        if doc.get('has_examples'):
            items.append("examples/")
        if doc.get('has_wiki'):
            items.append("wiki")

        if items:
            return ", ".join(items)
        else:
            return "Minimal"

    def generate_comparison(self, owner1, repo1, metrics1, score1,
                            owner2, repo2, metrics2, score2):
        """
        Generate markdown comparison report for two repositories.

        Args:
            owner1, repo1: First repository
            metrics1, score1: First repository's metrics and scores
            owner2, repo2: Second repository
            metrics2, score2: Second repository's metrics and scores

        Returns:
            Markdown-formatted string
        """
        repo1_name = f"{owner1}/{repo1}"
        repo2_name = f"{owner2}/{repo2}"
        lines = []

        # Header
        lines.append("# Repository Comparison Report")
        lines.append("")
        lines.append(f"**Comparing:** {repo1_name} vs {repo2_name}")
        lines.append(f"**Profile:** {score1['profile_name']}")
        lines.append(f"**Generated:** {datetime.now().strftime('%d %B %Y')}")
        lines.append("")

        # Overall Scores
        lines.append("## Overall Scores")
        lines.append("")
        lines.append("| Repository | Score | Interpretation |")
        lines.append("|------------|-------|----------------|")

        overall1 = score1['overall_score']
        overall2 = score2['overall_score']
        ind1, ind2 = self._get_comparison_indicator(overall1, overall2)

        lines.append(f"| {repo1_name} | {overall1:.1f} {ind1} | {score1['interpretation']} |")
        lines.append(f"| {repo2_name} | {overall2:.1f} {ind2} | {score2['interpretation']} |")
        lines.append("")

        # Metrics Breakdown
        lines.append("## Metrics Breakdown")
        lines.append("")
        lines.append(f"| Metric | {repo1_name} | {repo2_name} | Difference |")
        lines.append("|--------|-------------|-------------|------------|")

        metric_configs = [
            ('last_commit', 'Last Commit', lambda m: self._format_days_ago(
                (datetime.now() - m['commits']['last_commit_date']).days
                if m['commits']['last_commit_date'] else None
            )),
            ('commit_frequency', 'Commit Frequency', lambda m: f"{m['commits']['commit_frequency']:.2f}/day"),
            ('issues', 'Issue Management', lambda m: f"{m['issues']['open_issues']} open"),
            ('pull_requests', 'Pull Requests', lambda m: f"{m['pull_requests']['merge_rate']:.0%} merged"),
            ('contributors', 'Contributors', lambda m: f"{m['contributors']['total_contributors']} total"),
            ('releases', 'Releases', lambda m: self._format_days_ago(m['releases']['days_since_last_release'])),
            ('stars_forks', 'Stars/Forks', lambda m: f"{m['repo_info']['stars_forks_ratio']:.1f}"),
            ('ci_cd', 'CI/CD', lambda m: "✓" if m['ci_cd']['has_ci_cd'] else "✗"),
            ('documentation', 'Documentation', lambda m: self._format_doc_details(m['documentation'])),
        ]

        repo1_wins = 0
        repo2_wins = 0
        ties = 0

        for metric_key, metric_name, detail_fn in metric_configs:
            s1 = score1['metric_scores'].get(metric_key, {}).get('raw_score', 0)
            s2 = score2['metric_scores'].get(metric_key, {}).get('raw_score', 0)
            diff = s1 - s2
            ind1, ind2 = self._get_comparison_indicator(s1, s2)

            # Count wins
            if abs(diff) <= 1:
                ties += 1
            elif diff > 0:
                repo1_wins += 1
            else:
                repo2_wins += 1

            detail1 = detail_fn(metrics1)
            detail2 = detail_fn(metrics2)

            diff_str = f"{diff:+.1f}"
            lines.append(f"| {metric_name} | {s1:.1f} {ind1} ({detail1}) | {s2:.1f} {ind2} ({detail2}) | {diff_str} |")

        lines.append("")

        # Summary
        lines.append("## Summary")
        lines.append("")
        lines.append(f"- **{repo1_name} wins:** {repo1_wins} metrics")
        lines.append(f"- **{repo2_name} wins:** {repo2_wins} metrics")
        lines.append(f"- **Tied:** {ties} metrics")
        lines.append("")

        # Repository Details
        lines.append("## Repository Details")
        lines.append("")
        lines.append(f"| | {repo1_name} | {repo2_name} |")
        lines.append("|---|-------------|-------------|")
        lines.append(f"| Stars | {metrics1['repo_info']['stars']} | {metrics2['repo_info']['stars']} |")
        lines.append(f"| Forks | {metrics1['repo_info']['forks']} | {metrics2['repo_info']['forks']} |")
        lines.append(f"| Watchers | {metrics1['repo_info']['watchers']} | {metrics2['repo_info']['watchers']} |")
        lines.append(f"| Created | {self._format_date(metrics1['repo_info']['created_at'])} | {self._format_date(metrics2['repo_info']['created_at'])} |")
        lines.append("")

        # Footer
        lines.append("---")
        lines.append("")
        lines.append("*Report generated by [GitHub Health Checker](https://github.com/yourusername/github-health-checker)*")
        lines.append("")

        return "\n".join(lines)

    def _get_comparison_indicator(self, score1, score2):
        """Get comparison indicators for markdown."""
        diff = score1 - score2
        if abs(diff) <= 1:
            return "=", "="
        elif diff > 0:
            return "↑", "↓"
        else:
            return "↓", "↑"
