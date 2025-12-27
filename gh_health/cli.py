#!/usr/bin/env python3
"""
GitHub Repository Health Checker - CLI Entry Point
"""
import argparse
import sys
import os
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

from gh_health.metrics import GitHubMetricsCollector
from gh_health.scoring import HealthScorer
from gh_health.formatters.terminal import TerminalFormatter
from gh_health.formatters.markdown import MarkdownFormatter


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


def parse_repo_identifier(identifier):
    """
    Parse a GitHub repository identifier.

    Accepts:
    - owner/repo
    - https://github.com/owner/repo
    - https://github.com/owner/repo.git

    Returns: (owner, repo)
    """
    identifier = identifier.strip()

    # Remove .git suffix if present
    if identifier.endswith('.git'):
        identifier = identifier[:-4]

    # Handle full URLs
    if identifier.startswith('http://') or identifier.startswith('https://'):
        parts = identifier.split('github.com/')
        if len(parts) == 2:
            identifier = parts[1]
        else:
            raise ValueError(f"Invalid GitHub URL: {identifier}")

    # Handle owner/repo format
    parts = identifier.strip('/').split('/')
    if len(parts) >= 2:
        return parts[-2], parts[-1]
    else:
        raise ValueError(f"Invalid repository identifier: {identifier}. Use 'owner/repo' or full GitHub URL")


def find_profile_path(profile_name):
    """Find the path to a profile configuration file."""
    # Check in current directory first
    local_path = Path(f"{profile_name}.yaml")
    if local_path.exists():
        return local_path

    # Check in profiles directory relative to this script
    script_dir = Path(__file__).parent.parent
    profiles_dir = script_dir / "profiles"
    profile_path = profiles_dir / f"{profile_name}.yaml"

    if profile_path.exists():
        return profile_path

    raise FileNotFoundError(f"Profile '{profile_name}' not found. Tried: {local_path}, {profile_path}")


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


def main():
    parser = create_parser()
    args = parser.parse_args()

    if args.command == 'check':
        return run_check(args)
    elif args.command == 'compare':
        return run_compare(args)


if __name__ == '__main__':
    sys.exit(main())
