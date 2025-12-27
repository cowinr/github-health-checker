# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

GitHub Repository Health Checker - A CLI tool that evaluates the quality and maintenance status of public GitHub repositories. It collects metrics via the GitHub API and produces configurable health scores with terminal and markdown output.

## Commands

```bash
# Install for development
pip install -e .

# Run the CLI - check a single repository
gh-health check owner/repo
gh-health check owner/repo --profile fast-moving
gh-health check owner/repo --output report.md --no-terminal

# Compare two repositories side-by-side
gh-health compare owner/repo1 owner/repo2
gh-health compare owner/repo1 owner/repo2 --profile fast-moving
gh-health compare owner/repo1 owner/repo2 --format panels  # table, panels, or diff

# Run tests
python -m pytest tests/
python -m pytest tests/test_scoring.py -v  # Single test file

# Run a specific test
python -m pytest tests/test_scoring.py::TestScoring::test_score_last_commit_recent -v
```

## Architecture

```
gh_health/
├── cli.py          # Entry point, subcommand parsing (check/compare), orchestration
├── metrics.py      # GitHubMetricsCollector - fetches data from GitHub API
├── scoring.py      # HealthScorer - applies YAML profiles to calculate scores
└── formatters/
    ├── terminal.py # TerminalFormatter + ComparisonTerminalFormatter (table/panels/diff)
    └── markdown.py # MarkdownFormatter with generate() and generate_comparison()

profiles/           # YAML scoring profiles with weights and thresholds
    ├── general.yaml
    ├── fast-moving.yaml
    ├── stable-infrastructure.yaml
    └── content-curation.yaml
```

**Data flow:** CLI parses repo identifier(s) → `GitHubMetricsCollector.collect_all_metrics()` fetches from GitHub API (parallel for compare) → `HealthScorer.calculate_health_score()` applies profile weights → formatters render output.

## Key Patterns

- **Scoring profiles**: YAML files define metric weights (summing to 1.0) and thresholds. Each metric has a `_score_*` method in `HealthScorer` that returns 0-100 based on profile thresholds.
- **Profile lookup**: Checks current directory first, then `profiles/` directory relative to the package.
- **GitHub token**: Via `--token` flag or `GITHUB_TOKEN` environment variable for higher rate limits.
- **Repo identifier parsing**: Accepts `owner/repo` or full GitHub URLs, handles `.git` suffix and trailing slashes.

## Adding New Metrics

1. Add collection method to `GitHubMetricsCollector` in [metrics.py](gh_health/metrics.py)
2. Call it from `collect_all_metrics()` and add to the returned dict
3. Add scoring method `_score_<metric>()` to `HealthScorer` in [scoring.py](gh_health/scoring.py)
4. Add to `metric_scores` dict in `calculate_health_score()`
5. Add weight and thresholds to all profile YAML files
6. Update both formatters to display the new metric
