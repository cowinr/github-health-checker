# Repository Comparison Feature Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add a `compare` subcommand that evaluates two GitHub repositories side-by-side with three terminal output formats and win/lose indicators.

**Architecture:** Restructure CLI to use argparse subparsers (`check` for single repo, `compare` for two repos). Add `ComparisonTerminalFormatter` with three display methods and extend `MarkdownFormatter` with a comparison generator. Fetch metrics concurrently using `ThreadPoolExecutor`.

**Tech Stack:** Python 3, argparse subparsers, Rich (tables, panels, Text), concurrent.futures

---

## Task 1: Restructure CLI with Subparsers

**Files:**
- Modify: `gh_health/cli.py`
- Test: `tests/test_cli.py`

**Step 1: Write failing test for `check` subcommand**

Add to `tests/test_cli.py`:

```python
def test_check_subcommand_parser(self):
    """Test that check subcommand parses correctly."""
    from gh_health.cli import create_parser
    parser = create_parser()
    args = parser.parse_args(['check', 'owner/repo'])
    self.assertEqual(args.command, 'check')
    self.assertEqual(args.repository, 'owner/repo')
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_cli.py::TestCLI::test_check_subcommand_parser -v`
Expected: FAIL - `create_parser` does not exist

**Step 3: Write failing test for `compare` subcommand**

Add to `tests/test_cli.py`:

```python
def test_compare_subcommand_parser(self):
    """Test that compare subcommand parses correctly."""
    from gh_health.cli import create_parser
    parser = create_parser()
    args = parser.parse_args(['compare', 'owner/repo1', 'owner/repo2'])
    self.assertEqual(args.command, 'compare')
    self.assertEqual(args.repo1, 'owner/repo1')
    self.assertEqual(args.repo2, 'owner/repo2')

def test_compare_format_flag(self):
    """Test that compare accepts format flag."""
    from gh_health.cli import create_parser
    parser = create_parser()
    args = parser.parse_args(['compare', 'owner/repo1', 'owner/repo2', '--format', 'panels'])
    self.assertEqual(args.format, 'panels')

def test_compare_format_default(self):
    """Test that compare format defaults to table."""
    from gh_health.cli import create_parser
    parser = create_parser()
    args = parser.parse_args(['compare', 'owner/repo1', 'owner/repo2'])
    self.assertEqual(args.format, 'table')
```

**Step 4: Run tests to verify they fail**

Run: `python -m pytest tests/test_cli.py -v -k "compare or check_subcommand"`
Expected: FAIL - `create_parser` does not exist

**Step 5: Implement `create_parser()` function**

In `gh_health/cli.py`, add after the imports:

```python
def create_parser():
    """Create the argument parser with subcommands."""
    parser = argparse.ArgumentParser(
        description='Evaluate the health and maintenance status of GitHub repositories',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    subparsers = parser.add_subparsers(dest='command', required=True)

    # Check subcommand (single repo)
    check_parser = subparsers.add_parser(
        'check',
        help='Check health of a single repository',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    check_parser.add_argument(
        'repository',
        help='GitHub repository (owner/repo or full URL)'
    )
    check_parser.add_argument(
        '-p', '--profile',
        default='general',
        help='Scoring profile to use (default: general)'
    )
    check_parser.add_argument(
        '-o', '--output',
        help='Output markdown file path'
    )
    check_parser.add_argument(
        '--no-terminal',
        action='store_true',
        help='Skip terminal output'
    )
    check_parser.add_argument(
        '--no-markdown',
        action='store_true',
        help='Skip markdown output'
    )
    check_parser.add_argument(
        '--token',
        help='GitHub personal access token'
    )

    # Compare subcommand (two repos)
    compare_parser = subparsers.add_parser(
        'compare',
        help='Compare health of two repositories side-by-side',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    compare_parser.add_argument(
        'repo1',
        help='First GitHub repository (owner/repo or full URL)'
    )
    compare_parser.add_argument(
        'repo2',
        help='Second GitHub repository (owner/repo or full URL)'
    )
    compare_parser.add_argument(
        '-p', '--profile',
        default='general',
        help='Scoring profile to use for both repos (default: general)'
    )
    compare_parser.add_argument(
        '-f', '--format',
        choices=['table', 'panels', 'diff'],
        default='table',
        help='Terminal output format (default: table)'
    )
    compare_parser.add_argument(
        '-o', '--output',
        help='Output markdown file path'
    )
    compare_parser.add_argument(
        '--no-terminal',
        action='store_true',
        help='Skip terminal output'
    )
    compare_parser.add_argument(
        '--no-markdown',
        action='store_true',
        help='Skip markdown output'
    )
    compare_parser.add_argument(
        '--token',
        help='GitHub personal access token'
    )

    return parser
```

**Step 6: Run tests to verify they pass**

Run: `python -m pytest tests/test_cli.py -v -k "compare or check_subcommand"`
Expected: PASS

**Step 7: Commit**

```bash
git add gh_health/cli.py tests/test_cli.py
git commit -m "feat: add subparser structure for check and compare commands"
```

---

## Task 2: Refactor `main()` to Use Subparsers

**Files:**
- Modify: `gh_health/cli.py`

**Step 1: Extract single-repo logic into `run_check()`**

In `gh_health/cli.py`, refactor `main()` into:

```python
def run_check(args):
    """Run health check on a single repository."""
    # Parse repository identifier
    try:
        owner, repo = parse_repo_identifier(args.repository)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    # Find profile path
    try:
        profile_path = find_profile_path(args.profile)
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    # Determine output path
    if args.output:
        output_path = Path(args.output)
    else:
        output_path = Path(f"{repo}-health-report.md")

    # Get GitHub token from args or environment
    token = args.token or os.getenv('GITHUB_TOKEN')

    try:
        # Collect metrics
        if not args.no_terminal:
            print(f"\n🔍 Analysing {owner}/{repo}...\n")

        collector = GitHubMetricsCollector(owner, repo, token=token)
        metrics = collector.collect_all_metrics()

        # Score the repository
        scorer = HealthScorer(profile_path)
        score_result = scorer.calculate_health_score(metrics)

        # Generate terminal output
        if not args.no_terminal:
            terminal_formatter = TerminalFormatter()
            terminal_formatter.display(owner, repo, metrics, score_result)

        # Generate markdown output
        if not args.no_markdown:
            markdown_formatter = MarkdownFormatter()
            markdown_content = markdown_formatter.generate(owner, repo, metrics, score_result)

            output_path.write_text(markdown_content)

            if not args.no_terminal:
                print(f"\n📄 Report saved to: {output_path}")

        return 0

    except Exception as e:
        print(f"\n❌ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


def main():
    parser = create_parser()
    args = parser.parse_args()

    if args.command == 'check':
        return run_check(args)
    elif args.command == 'compare':
        # Placeholder for compare - will implement in later tasks
        print("Compare command not yet implemented")
        return 1


if __name__ == '__main__':
    sys.exit(main())
```

**Step 2: Run existing tests to verify refactor didn't break anything**

Run: `python -m pytest tests/test_cli.py -v`
Expected: PASS

**Step 3: Manually test the CLI still works**

Run: `gh-health check --help`
Expected: Shows help for check subcommand

**Step 4: Commit**

```bash
git add gh_health/cli.py
git commit -m "refactor: extract run_check() and wire up main() to subparsers"
```

---

## Task 3: Add Parallel Metrics Fetching Helper

**Files:**
- Modify: `gh_health/cli.py`

**Step 1: Add `fetch_metrics_parallel()` function**

In `gh_health/cli.py`, add after imports:

```python
from concurrent.futures import ThreadPoolExecutor, as_completed
```

Then add the helper function:

```python
def fetch_metrics_parallel(repos, token=None, quiet=False):
    """
    Fetch metrics for multiple repositories in parallel.

    Args:
        repos: List of (owner, repo) tuples
        token: Optional GitHub token
        quiet: If True, suppress progress messages

    Returns:
        Dictionary mapping "owner/repo" to metrics dict

    Raises:
        Exception with message indicating which repo failed
    """
    results = {}
    errors = {}

    def fetch_one(owner, repo):
        collector = GitHubMetricsCollector(owner, repo, token=token)
        return f"{owner}/{repo}", collector.collect_all_metrics()

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = {
            executor.submit(fetch_one, owner, repo): f"{owner}/{repo}"
            for owner, repo in repos
        }

        for future in as_completed(futures):
            repo_name = futures[future]
            try:
                name, metrics = future.result()
                results[name] = metrics
            except Exception as e:
                errors[repo_name] = str(e)

    if errors:
        error_msgs = [f"{repo}: {msg}" for repo, msg in errors.items()]
        raise Exception("Failed to fetch metrics:\n" + "\n".join(error_msgs))

    return results
```

**Step 2: Commit**

```bash
git add gh_health/cli.py
git commit -m "feat: add parallel metrics fetching helper"
```

---

## Task 4: Implement `run_compare()` Skeleton

**Files:**
- Modify: `gh_health/cli.py`

**Step 1: Add `run_compare()` function**

In `gh_health/cli.py`:

```python
def run_compare(args):
    """Run comparison between two repositories."""
    # Parse repository identifiers
    try:
        owner1, repo1 = parse_repo_identifier(args.repo1)
        owner2, repo2 = parse_repo_identifier(args.repo2)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    # Find profile path
    try:
        profile_path = find_profile_path(args.profile)
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    # Determine output path
    if args.output:
        output_path = Path(args.output)
    else:
        output_path = Path(f"{repo1}-vs-{repo2}-comparison.md")

    # Get GitHub token
    token = args.token or os.getenv('GITHUB_TOKEN')

    try:
        if not args.no_terminal:
            print(f"\n🔍 Comparing {owner1}/{repo1} vs {owner2}/{repo2}...\n")

        # Fetch metrics in parallel
        repos = [(owner1, repo1), (owner2, repo2)]
        all_metrics = fetch_metrics_parallel(repos, token=token, quiet=args.no_terminal)

        metrics1 = all_metrics[f"{owner1}/{repo1}"]
        metrics2 = all_metrics[f"{owner2}/{repo2}"]

        # Score both repositories
        scorer = HealthScorer(profile_path)
        score1 = scorer.calculate_health_score(metrics1)
        score2 = scorer.calculate_health_score(metrics2)

        # Generate terminal output
        if not args.no_terminal:
            from gh_health.formatters.terminal import ComparisonTerminalFormatter
            formatter = ComparisonTerminalFormatter()
            formatter.display(
                owner1, repo1, metrics1, score1,
                owner2, repo2, metrics2, score2,
                format_type=args.format
            )

        # Generate markdown output
        if not args.no_markdown:
            markdown_formatter = MarkdownFormatter()
            markdown_content = markdown_formatter.generate_comparison(
                owner1, repo1, metrics1, score1,
                owner2, repo2, metrics2, score2
            )
            output_path.write_text(markdown_content)

            if not args.no_terminal:
                print(f"\n📄 Comparison report saved to: {output_path}")

        return 0

    except Exception as e:
        print(f"\n❌ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1
```

**Step 2: Update `main()` to call `run_compare()`**

```python
def main():
    parser = create_parser()
    args = parser.parse_args()

    if args.command == 'check':
        return run_check(args)
    elif args.command == 'compare':
        return run_compare(args)
```

**Step 3: Commit**

```bash
git add gh_health/cli.py
git commit -m "feat: implement run_compare() skeleton"
```

---

## Task 5: Create `ComparisonTerminalFormatter` - Table Format

**Files:**
- Modify: `gh_health/formatters/terminal.py`
- Test: `tests/test_formatters.py` (new file)

**Step 1: Write failing test for table format**

Create `tests/test_formatters.py`:

```python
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


if __name__ == '__main__':
    unittest.main()
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_formatters.py::TestComparisonTerminalFormatter::test_comparison_formatter_exists -v`
Expected: FAIL - `ComparisonTerminalFormatter` does not exist

**Step 3: Implement `ComparisonTerminalFormatter` with table format**

Add to `gh_health/formatters/terminal.py`:

```python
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
        # Placeholder - implement in next task
        self._display_table(owner1, repo1, metrics1, score1,
                           owner2, repo2, metrics2, score2)

    def _display_diff(self, owner1, repo1, metrics1, score1,
                      owner2, repo2, metrics2, score2):
        """Display only significant differences."""
        # Placeholder - implement in next task
        self._display_table(owner1, repo1, metrics1, score1,
                           owner2, repo2, metrics2, score2)
```

**Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_formatters.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add gh_health/formatters/terminal.py tests/test_formatters.py
git commit -m "feat: add ComparisonTerminalFormatter with table format"
```

---

## Task 6: Implement Panels Format

**Files:**
- Modify: `gh_health/formatters/terminal.py`
- Test: `tests/test_formatters.py`

**Step 1: Write failing test for panels format**

Add to `tests/test_formatters.py`:

```python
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
```

**Step 2: Implement `_display_panels()`**

Replace the placeholder in `gh_health/formatters/terminal.py`:

```python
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
```

**Step 3: Run tests to verify they pass**

Run: `python -m pytest tests/test_formatters.py -v`
Expected: PASS

**Step 4: Commit**

```bash
git add gh_health/formatters/terminal.py tests/test_formatters.py
git commit -m "feat: implement panels format for comparison output"
```

---

## Task 7: Implement Diff Format

**Files:**
- Modify: `gh_health/formatters/terminal.py`
- Test: `tests/test_formatters.py`

**Step 1: Write failing test for diff format**

Add to `tests/test_formatters.py`:

```python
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
```

**Step 2: Implement `_display_diff()`**

Replace the placeholder in `gh_health/formatters/terminal.py`:

```python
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
```

**Step 3: Run tests to verify they pass**

Run: `python -m pytest tests/test_formatters.py -v`
Expected: PASS

**Step 4: Commit**

```bash
git add gh_health/formatters/terminal.py tests/test_formatters.py
git commit -m "feat: implement diff format for comparison output"
```

---

## Task 8: Implement Markdown Comparison Output

**Files:**
- Modify: `gh_health/formatters/markdown.py`
- Test: `tests/test_formatters.py`

**Step 1: Write failing test for markdown comparison**

Add to `tests/test_formatters.py`:

```python
class TestMarkdownComparison(unittest.TestCase):
    """Test MarkdownFormatter comparison output."""

    def setUp(self):
        """Set up test fixtures - same as TestComparisonTerminalFormatter."""
        # Copy the same setUp from TestComparisonTerminalFormatter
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
```

**Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_formatters.py::TestMarkdownComparison -v`
Expected: FAIL - `generate_comparison` does not exist

**Step 3: Implement `generate_comparison()` in `MarkdownFormatter`**

Add to `gh_health/formatters/markdown.py`:

```python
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
```

**Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_formatters.py::TestMarkdownComparison -v`
Expected: PASS

**Step 5: Commit**

```bash
git add gh_health/formatters/markdown.py tests/test_formatters.py
git commit -m "feat: implement markdown comparison report generation"
```

---

## Task 9: Integration Test - End-to-End

**Files:**
- Test: Manual testing

**Step 1: Run full comparison command**

Run: `gh-health compare microsoft/vscode google/material-design-icons --profile general`

Expected: Should display side-by-side comparison in table format

**Step 2: Test panels format**

Run: `gh-health compare microsoft/vscode google/material-design-icons --format panels`

Expected: Should display panels with progress bars

**Step 3: Test diff format**

Run: `gh-health compare microsoft/vscode google/material-design-icons --format diff`

Expected: Should display only significant differences

**Step 4: Test markdown output**

Run: `gh-health compare microsoft/vscode google/material-design-icons --no-terminal`

Check: Verify `vscode-vs-material-design-icons-comparison.md` was created with correct format

**Step 5: Commit any fixes needed**

```bash
git add -A
git commit -m "fix: address integration test issues"
```

---

## Task 10: Run Full Test Suite and Final Commit

**Step 1: Run all tests**

Run: `python -m pytest tests/ -v`

Expected: All tests pass

**Step 2: Final commit if any cleanup needed**

```bash
git add -A
git commit -m "chore: final cleanup for compare feature"
```
