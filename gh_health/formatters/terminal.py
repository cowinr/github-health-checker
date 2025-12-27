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


class ComparisonTerminalFormatter:
    """Formats comparison results for terminal display."""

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

    def _get_winner_indicator(self, score1, score2):
        """Get win/lose indicators for two scores."""
        diff = score1 - score2
        if abs(diff) <= 1:
            return "[dim]=[/dim]", "[dim]=[/dim]"
        elif diff > 0:
            return "[green]▲[/green]", "[red]▼[/red]"
        else:
            return "[red]▼[/red]", "[green]▲[/green]"

    def _format_days_ago(self, days):
        """Format days ago value."""
        if days is None:
            return "N/A"
        if days == 0:
            return "Today"
        elif days == 1:
            return "Yesterday"
        else:
            return f"{days} days"

    def _format_doc_details(self, doc):
        """Format documentation details."""
        items = []
        if doc.get('has_readme'):
            items.append("README")
        if doc.get('has_license'):
            items.append("LICENSE")
        if doc.get('has_contributing'):
            items.append("CONTRIB")
        if doc.get('has_examples'):
            items.append("examples")
        return ", ".join(items) if items else "Minimal"

    def display(self, owner1, repo1, metrics1, score1,
                owner2, repo2, metrics2, score2, format_type='table'):
        """Display comparison results."""
        if format_type == 'table':
            self._display_table(owner1, repo1, metrics1, score1,
                               owner2, repo2, metrics2, score2)
        elif format_type == 'panels':
            self._display_panels(owner1, repo1, metrics1, score1,
                                owner2, repo2, metrics2, score2)
        elif format_type == 'diff':
            self._display_diff(owner1, repo1, metrics1, score1,
                              owner2, repo2, metrics2, score2)

    def _display_table(self, owner1, repo1, metrics1, score1,
                       owner2, repo2, metrics2, score2):
        """Display comparison as a two-column table."""
        repo1_name = f"{owner1}/{repo1}"
        repo2_name = f"{owner2}/{repo2}"

        # Header
        self.console.print()
        header_panel = Panel(
            f"[bold]{repo1_name}[/bold]  vs  [bold]{repo2_name}[/bold]",
            title="[bold cyan]Repository Comparison[/bold cyan]",
            border_style="cyan"
        )
        self.console.print(header_panel)
        self.console.print()

        # Overall scores
        overall1 = score1['overall_score']
        overall2 = score2['overall_score']
        ind1, ind2 = self._get_winner_indicator(overall1, overall2)

        self.console.print(
            f"[bold]Overall Score:[/bold]  "
            f"{self._format_score(overall1)} {ind1}  vs  "
            f"{self._format_score(overall2)} {ind2}"
        )
        self.console.print(
            f"[dim]{score1['interpretation']}[/dim]  vs  "
            f"[dim]{score2['interpretation']}[/dim]"
        )
        self.console.print()

        # Profile info
        self.console.print(f"[dim]Profile: {score1['profile_name']}[/dim]")
        self.console.print()

        # Metrics table
        table = Table(title="Metrics Breakdown", show_header=True, header_style="bold")
        table.add_column("Metric", style="cyan", width=18)
        table.add_column(repo1_name, justify="left", width=28)
        table.add_column(repo2_name, justify="left", width=28)

        # Build metric rows
        metric_rows = self._build_metric_rows(metrics1, score1, metrics2, score2)
        for metric_name, val1, val2 in metric_rows:
            table.add_row(metric_name, val1, val2)

        self.console.print(table)
        self.console.print()

    def _build_metric_rows(self, metrics1, score1, metrics2, score2):
        """Build rows for comparison table."""
        rows = []

        metric_configs = [
            ('last_commit', 'Last Commit', lambda m: self._format_days_ago(
                (datetime.now() - m['commits']['last_commit_date']).days
                if m['commits']['last_commit_date'] else None
            )),
            ('commit_frequency', 'Commit Freq', lambda m: f"{m['commits']['commit_frequency']:.2f}/day"),
            ('issues', 'Issues', lambda m: f"{m['issues']['open_issues']} open"),
            ('pull_requests', 'Pull Requests', lambda m: f"{m['pull_requests']['merge_rate']:.0%} merged"),
            ('contributors', 'Contributors', lambda m: f"{m['contributors']['total_contributors']} total"),
            ('releases', 'Releases', lambda m: self._format_days_ago(m['releases']['days_since_last_release'])),
            ('stars_forks', 'Stars/Forks', lambda m: f"{m['repo_info']['stars_forks_ratio']:.1f}"),
            ('ci_cd', 'CI/CD', lambda m: "✓" if m['ci_cd']['has_ci_cd'] else "✗"),
            ('documentation', 'Documentation', lambda m: self._format_doc_details(m['documentation'])),
        ]

        for metric_key, metric_name, detail_fn in metric_configs:
            s1 = score1['metric_scores'].get(metric_key, {}).get('raw_score', 0)
            s2 = score2['metric_scores'].get(metric_key, {}).get('raw_score', 0)
            ind1, ind2 = self._get_winner_indicator(s1, s2)

            detail1 = detail_fn(metrics1)
            detail2 = detail_fn(metrics2)

            val1 = f"{self._format_score(s1)} {ind1} ({detail1})"
            val2 = f"{self._format_score(s2)} {ind2} ({detail2})"

            rows.append((metric_name, val1, val2))

        return rows

    def _display_panels(self, owner1, repo1, metrics1, score1,
                        owner2, repo2, metrics2, score2):
        """Display comparison as stacked panels with bars."""
        repo1_name = f"{owner1}/{repo1}"
        repo2_name = f"{owner2}/{repo2}"

        # Header
        self.console.print()
        header_panel = Panel(
            f"[bold]{repo1_name}[/bold]  vs  [bold]{repo2_name}[/bold]",
            title="[bold cyan]Repository Comparison[/bold cyan]",
            border_style="cyan"
        )
        self.console.print(header_panel)
        self.console.print()

        # Overall scores panel
        overall1 = score1['overall_score']
        overall2 = score2['overall_score']
        ind1, ind2 = self._get_winner_indicator(overall1, overall2)

        overall_content = (
            f"{repo1_name}: {self._format_score(overall1)} {ind1}  "
            f"{self._make_bar(overall1)}  {score1['interpretation']}\n"
            f"{repo2_name}: {self._format_score(overall2)} {ind2}  "
            f"{self._make_bar(overall2)}  {score2['interpretation']}"
        )
        self.console.print(Panel(overall_content, title="Overall Score", border_style="bold"))
        self.console.print()

        # Profile info
        self.console.print(f"[dim]Profile: {score1['profile_name']}[/dim]")
        self.console.print()

        # Metric panels
        metric_configs = [
            ('last_commit', 'Last Commit', lambda m: self._format_days_ago(
                (datetime.now() - m['commits']['last_commit_date']).days
                if m['commits']['last_commit_date'] else None
            )),
            ('commit_frequency', 'Commit Frequency', lambda m: f"{m['commits']['commit_frequency']:.2f}/day"),
            ('issues', 'Issue Management', lambda m: f"{m['issues']['open_issues']} open, avg {m['issues']['avg_open_issue_age_days']:.0f} days"),
            ('pull_requests', 'Pull Requests', lambda m: f"{m['pull_requests']['merge_rate']:.0%} merged"),
            ('contributors', 'Contributors', lambda m: f"{m['contributors']['total_contributors']} total, {m['contributors']['top_contributor_percentage']:.0f}% top"),
            ('releases', 'Releases', lambda m: self._format_days_ago(m['releases']['days_since_last_release'])),
            ('stars_forks', 'Stars/Forks Ratio', lambda m: f"{m['repo_info']['stars_forks_ratio']:.1f}"),
            ('ci_cd', 'CI/CD', lambda m: "Present ✓" if m['ci_cd']['has_ci_cd'] else "Not found ✗"),
            ('documentation', 'Documentation', lambda m: self._format_doc_details(m['documentation'])),
        ]

        for metric_key, metric_name, detail_fn in metric_configs:
            s1 = score1['metric_scores'].get(metric_key, {}).get('raw_score', 0)
            s2 = score2['metric_scores'].get(metric_key, {}).get('raw_score', 0)
            ind1, ind2 = self._get_winner_indicator(s1, s2)

            detail1 = detail_fn(metrics1)
            detail2 = detail_fn(metrics2)

            content = (
                f"{repo1_name}: {self._format_score(s1)} {ind1}  "
                f"{self._make_bar(s1)}  {detail1}\n"
                f"{repo2_name}: {self._format_score(s2)} {ind2}  "
                f"{self._make_bar(s2)}  {detail2}"
            )
            self.console.print(Panel(content, title=metric_name))

        self.console.print()

    def _make_bar(self, score, width=20):
        """Create a progress bar for a score."""
        filled = int(score / 100 * width)
        empty = width - filled
        colour = self._get_score_colour(score)
        return f"[{colour}]{'█' * filled}[/{colour}][dim]{'░' * empty}[/dim]"

    def _display_diff(self, owner1, repo1, metrics1, score1,
                      owner2, repo2, metrics2, score2):
        """Display only significant differences."""
        repo1_name = f"{owner1}/{repo1}"
        repo2_name = f"{owner2}/{repo2}"
        diff_threshold = 10  # Points difference to be "significant"

        # Header
        self.console.print()
        header_panel = Panel(
            f"[bold]{repo1_name}[/bold]  vs  [bold]{repo2_name}[/bold]",
            title="[bold cyan]Repository Comparison (Differences)[/bold cyan]",
            border_style="cyan"
        )
        self.console.print(header_panel)
        self.console.print()

        # Overall scores
        overall1 = score1['overall_score']
        overall2 = score2['overall_score']
        overall_diff = overall1 - overall2
        ind1, ind2 = self._get_winner_indicator(overall1, overall2)

        self.console.print(
            f"[bold]Overall Score:[/bold]  "
            f"{self._format_score(overall1)} {ind1}  vs  "
            f"{self._format_score(overall2)} {ind2}  "
            f"([{'green' if overall_diff > 0 else 'red'}]{overall_diff:+.1f}[/{'green' if overall_diff > 0 else 'red'}])"
        )
        self.console.print()

        # Profile info
        self.console.print(f"[dim]Profile: {score1['profile_name']}[/dim]")
        self.console.print()

        # Categorise metrics
        significant_diffs = []
        similar_metrics = []

        metric_names = {
            'last_commit': 'Last Commit',
            'commit_frequency': 'Commit Frequency',
            'issues': 'Issue Management',
            'pull_requests': 'Pull Requests',
            'contributors': 'Contributors',
            'releases': 'Releases',
            'stars_forks': 'Stars/Forks',
            'ci_cd': 'CI/CD',
            'documentation': 'Documentation',
        }

        for metric_key, metric_name in metric_names.items():
            s1 = score1['metric_scores'].get(metric_key, {}).get('raw_score', 0)
            s2 = score2['metric_scores'].get(metric_key, {}).get('raw_score', 0)
            diff = s1 - s2

            if abs(diff) > diff_threshold:
                winner = repo1_name if diff > 0 else repo2_name
                significant_diffs.append((metric_name, s1, s2, diff, winner))
            else:
                similar_metrics.append(metric_name)

        # Display significant differences
        if significant_diffs:
            self.console.print(f"[bold]Significant Differences (>{diff_threshold} points):[/bold]")
            self.console.print()

            for metric_name, s1, s2, diff, winner in significant_diffs:
                diff_colour = "green" if diff > 0 else "red"
                self.console.print(
                    f"  [cyan]{metric_name}:[/cyan]  "
                    f"{self._format_score(s1)} vs {self._format_score(s2)}  "
                    f"([{diff_colour}]{diff:+.1f}[/{diff_colour}] {winner})"
                )

            self.console.print()

        # Display similar metrics summary
        if similar_metrics:
            self.console.print(
                f"[dim]Similar Metrics (≤{diff_threshold} points): "
                f"{len(similar_metrics)} metrics - {', '.join(similar_metrics)}[/dim]"
            )
            self.console.print()
