# Side-by-Side Repository Comparison Feature

**Date:** 27 December 2025
**Status:** Approved

## Overview

Add a `compare` subcommand that evaluates two GitHub repositories side-by-side, showing the same metrics as the single-repo analysis but with visual indicators highlighting which repository scores better on each metric.

## CLI Interface

```bash
# Basic usage
gh-health compare owner/repo1 owner/repo2

# With options
gh-health compare owner/repo1 owner/repo2 --profile fast-moving
gh-health compare owner/repo1 owner/repo2 --format table|panels|diff
gh-health compare owner/repo1 owner/repo2 --output comparison.md --no-terminal
```

### Arguments

- `repo1` — First repository (positional)
- `repo2` — Second repository (positional)

### Flags

| Flag | Short | Default | Description |
|------|-------|---------|-------------|
| `--profile` | `-p` | `general` | Scoring profile (same for both repos) |
| `--format` | `-f` | `table` | Terminal display: `table`, `panels`, or `diff` |
| `--output` | `-o` | `{repo1}-vs-{repo2}-comparison.md` | Markdown output path |
| `--no-terminal` | | | Skip terminal output |
| `--no-markdown` | | | Skip markdown output |
| `--token` | | | GitHub personal access token |

## Data Flow

```
CLI parses two repo identifiers
    → Fetch metrics for repo1 (GitHubMetricsCollector)
    → Fetch metrics for repo2 (GitHubMetricsCollector)  [concurrent]
    → Score both with same profile (HealthScorer)
    → Pass both results to comparison formatter
    → Formatter calculates deltas and renders with indicators
```

## Terminal Output Formats

### A) Table format (default)

```
┌─────────────────────────────────────────────────────────────────────┐
│                     Repository Comparison                            │
│                   owner/repo1  vs  owner/repo2                       │
└─────────────────────────────────────────────────────────────────────┘

Overall Score:  85.2 ▲  vs  72.1 ▼

┌──────────────────┬─────────────────────┬─────────────────────┐
│ Metric           │ owner/repo1         │ owner/repo2         │
├──────────────────┼─────────────────────┼─────────────────────┤
│ Last Commit      │ 92.0 ▲  (2 days)    │ 65.0 ▼  (45 days)   │
│ Commit Frequency │ 78.5 ▲  (1.2/day)   │ 45.0 ▼  (0.3/day)   │
│ ...              │                     │                     │
└──────────────────┴─────────────────────┴─────────────────────┘
```

### B) Panels format

```
┌─ Last Commit ────────────────────────────────────────┐
│  owner/repo1:  92.0  ████████████████████░░  2 days  │
│  owner/repo2:  65.0  █████████████░░░░░░░░░  45 days │
└──────────────────────────────────────────────────────┘

┌─ Commit Frequency ───────────────────────────────────┐
│  owner/repo1:  78.5  ███████████████░░░░░░  1.2/day  │
│  owner/repo2:  45.0  █████████░░░░░░░░░░░░  0.3/day  │
└──────────────────────────────────────────────────────┘
```

### C) Diff format

```
Significant Differences (>10 points):
  Last Commit:       92.0 vs 65.0  (+27.0 repo1)
  Commit Frequency:  78.5 vs 45.0  (+33.5 repo1)
  CI/CD:             40.0 vs 85.0  (+45.0 repo2)

Similar Metrics (≤10 points): 6 metrics omitted
```

## Win/Lose Indicators

- **Terminal:** Green `▲` for higher score, red `▼` for lower, dim `=` for equal (within 1 point)
- **Markdown:** `↑` / `↓` / `=` symbols with the score values

## Markdown Output

Fixed table format regardless of terminal format flag:

```markdown
# Repository Comparison Report

**Comparing:** owner/repo1 vs owner/repo2
**Profile:** general
**Generated:** 27 December 2025

## Overall Scores

| Repository | Score | Interpretation |
|------------|-------|----------------|
| owner/repo1 | 85.2 ↑ | Healthy |
| owner/repo2 | 72.1 ↓ | Needs Attention |

## Metrics Breakdown

| Metric | owner/repo1 | owner/repo2 | Difference |
|--------|-------------|-------------|------------|
| Last Commit | 92.0 ↑ (2 days ago) | 65.0 ↓ (45 days ago) | +27.0 |
| Commit Frequency | 78.5 ↑ (1.2/day) | 45.0 ↓ (0.3/day) | +33.5 |
| Issue Management | 70.0 = | 71.0 = | -1.0 |

## Summary

- **owner/repo1 wins:** 6 metrics
- **owner/repo2 wins:** 2 metrics
- **Tied:** 1 metric

## Repository Details

| | owner/repo1 | owner/repo2 |
|---|-------------|-------------|
| Stars | 1,234 | 567 |
| Forks | 89 | 45 |
| Created | 15 March 2020 | 8 January 2022 |
```

## Error Handling

- If either repository doesn't exist or is inaccessible, fail early with a clear message indicating which repo failed
- Rate limiting: report which repo couldn't be fetched if rate-limited

## Implementation

### File Changes

| File | Change |
|------|--------|
| `gh_health/cli.py` | Add subparser for `compare`, restructure to use subcommands |
| `gh_health/formatters/terminal.py` | Add `ComparisonTerminalFormatter` class with three display methods |
| `gh_health/formatters/markdown.py` | Add `generate_comparison()` method |
| `tests/test_cli.py` | Add tests for compare subcommand parsing |

### No Changes Required

- `gh_health/metrics.py` — Already handles single repos, will be called twice
- `gh_health/scoring.py` — Already handles single repos, will be called twice

### Parallel Fetching

Metrics for both repositories will be fetched concurrently using `concurrent.futures.ThreadPoolExecutor` to reduce wait time.
