"""
Terminal Output Formatter

Provides rich, colour-coded terminal output for health check results.
"""
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from datetime import datetime


class TerminalFormatter:
    """Formats health check results for terminal display using rich."""

    def __init__(self):
        self.console = Console()

    def _get_score_colour(self, score):
        """Get colour for a score value."""
        if score >= 80:
            return "green"
        elif score >= 60:
            return "yellow"
        elif score >= 40:
            return "orange3"
        else:
            return "red"

    def _format_score(self, score):
        """Format a score with colour."""
        colour = self._get_score_colour(score)
        return f"[{colour}]{score:.1f}[/{colour}]"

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

    def display(self, owner, repo, metrics, score_result):
        """
        Display formatted health check results in terminal.

        Args:
            owner: Repository owner
            repo: Repository name
            metrics: Collected metrics
            score_result: Scoring results
        """
        # Header
        self.console.print()
        self.console.print(f"[bold cyan]Repository Health Report[/bold cyan]")
        self.console.print(f"[bold]{owner}/{repo}[/bold]")
        self.console.print()

        # Overall score
        overall = score_result['overall_score']
        interpretation = score_result['interpretation']
        description = score_result['description']

        score_colour = self._get_score_colour(overall)

        score_panel = Panel(
            f"[bold {score_colour}]{overall:.1f}/100[/bold {score_colour}]\n"
            f"[{score_colour}]{interpretation}[/{score_colour}]\n"
            f"{description}",
            title="Overall Health Score",
            border_style=score_colour
        )
        self.console.print(score_panel)
        self.console.print()

        # Profile info
        self.console.print(
            f"[dim]Profile: {score_result['profile_name']} - "
            f"{score_result['profile_description']}[/dim]"
        )
        self.console.print()

        # Metrics breakdown table
        table = Table(title="Metrics Breakdown", show_header=True, header_style="bold")
        table.add_column("Metric", style="cyan", width=25)
        table.add_column("Score", justify="right", width=10)
        table.add_column("Weight", justify="right", width=8)
        table.add_column("Details", width=40)

        # Add rows for each metric
        metrics_data = {
            'last_commit': (
                "Last Commit",
                self._format_days_ago(
                    (datetime.now() - metrics['commits']['last_commit_date']).days
                    if metrics['commits']['last_commit_date'] else None
                )
            ),
            'commit_frequency': (
                "Commit Frequency",
                f"{metrics['commits']['commit_frequency']:.2f} commits/day"
            ),
            'issues': (
                "Issue Management",
                f"{metrics['issues']['open_issues']} open, "
                f"avg age {metrics['issues']['avg_open_issue_age_days']:.0f} days"
            ),
            'pull_requests': (
                "Pull Requests",
                f"{metrics['pull_requests']['merge_rate']:.0%} merge rate"
            ),
            'contributors': (
                "Contributors",
                f"{metrics['contributors']['total_contributors']} total, "
                f"{metrics['contributors']['top_contributor_percentage']:.0f}% top contributor"
            ),
            'releases': (
                "Releases",
                self._format_days_ago(metrics['releases']['days_since_last_release'])
            ),
            'stars_forks': (
                "Stars/Forks Ratio",
                f"{metrics['repo_info']['stars_forks_ratio']:.1f} "
                f"({metrics['repo_info']['stars']} ⭐ / {metrics['repo_info']['forks']} 🍴)"
            ),
            'ci_cd': (
                "CI/CD",
                "Present ✓" if metrics['ci_cd']['has_ci_cd'] else "Not found ✗"
            ),
            'documentation': (
                "Documentation",
                self._format_doc_details(metrics['documentation'])
            ),
        }

        for metric_key, (metric_name, details) in metrics_data.items():
            score_data = score_result['metric_scores'].get(metric_key, {})
            raw_score = score_data.get('raw_score', 0)
            weight = score_data.get('weight', 0)

            table.add_row(
                metric_name,
                self._format_score(raw_score),
                f"{weight:.1%}",
                details
            )

        self.console.print(table)
        self.console.print()

        # Repository info
        info_table = Table(show_header=False, box=None)
        info_table.add_column("Key", style="dim")
        info_table.add_column("Value")

        repo_info = metrics['repo_info']
        info_table.add_row("Created", self._format_date(repo_info['created_at']))
        info_table.add_row("Last Updated", self._format_date(repo_info['updated_at']))
        info_table.add_row("Stars", str(repo_info['stars']))
        info_table.add_row("Forks", str(repo_info['forks']))
        info_table.add_row("Watchers", str(repo_info['watchers']))

        if repo_info['description']:
            info_table.add_row("Description", repo_info['description'])

        self.console.print(Panel(info_table, title="Repository Information"))
        self.console.print()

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

        if items:
            return ", ".join(items)
        else:
            return "Minimal documentation"
