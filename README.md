# GitHub Repository Health Checker

A command-line tool that evaluates the quality and maintenance status of public GitHub repositories. Quickly assess whether a repository is actively maintained, well-documented, and worth investigating further.

## Features

- 🔍 **Comprehensive Metrics** - Analyses commits, issues, pull requests, releases, documentation, and more
- 📊 **Configurable Scoring Profiles** - Different evaluation criteria for different project types
- 🎨 **Rich Terminal Output** - Colour-coded, easy-to-read health reports
- 📝 **Markdown Reports** - Generate shareable health assessment documents
- 🚀 **Zero Configuration** - Works out of the box with sensible defaults
- ⚡ **Fast** - Minimal dependencies, efficient API usage

## Installation

### Using pip (recommended)

```bash
pip install github-health-checker
```

### From source

```bash
git clone https://github.com/yourusername/github-health-checker.git
cd github-health-checker
pip install -e .
```

## Quick Start

Check a repository's health:

```bash
gh-health check owner/repo
```

Or use a full GitHub URL:

```bash
gh-health check https://github.com/owner/repo
```

Compare two repositories side-by-side:

```bash
gh-health compare owner/repo1 owner/repo2
```

## Usage

### Checking a Single Repository

```bash
# Check with default "general" profile
gh-health check torvalds/linux

# Use a specific scoring profile
gh-health check langchain-ai/langchain --profile fast-moving

# Generate markdown report only (no terminal output)
gh-health check python/cpython --no-terminal --output python-report.md

# Show terminal output only (skip markdown)
gh-health check facebook/react --no-markdown
```

### Comparing Two Repositories

Compare similar projects to help choose between alternatives:

```bash
# Compare two HTTP libraries
gh-health compare psf/requests httpx-python/httpx

# Compare with a specific profile
gh-health compare langchain-ai/langchain microsoft/autogen --profile fast-moving

# Choose output format: table (default), panels, or diff
gh-health compare owner/repo1 owner/repo2 --format panels
gh-health compare owner/repo1 owner/repo2 --format diff

# Save comparison to markdown
gh-health compare owner/repo1 owner/repo2 --output comparison.md
```

### With GitHub Token

For higher API rate limits (recommended for frequent use):

```bash
# Via command line
gh-health check owner/repo --token YOUR_GITHUB_TOKEN

# Via environment variable
export GITHUB_TOKEN=YOUR_GITHUB_TOKEN
gh-health check owner/repo
```

[Get a GitHub personal access token](https://github.com/settings/tokens) (no scopes needed for public repositories)

## Scoring Profiles

The tool includes four built-in profiles:

### General (Default)

Balanced scoring suitable for most repositories. Weighs all factors equally.

```bash
gh-health check owner/repo --profile general
```

**Best for:** General-purpose libraries, tools, and applications

### Fast-Moving

Optimised for rapidly evolving projects. Heavily penalises staleness and values frequent updates.

```bash
gh-health check anthropics/anthropic-sdk-python --profile fast-moving
```

**Best for:**
- AI tools and agent frameworks
- Experimental projects
- Rapidly evolving libraries
- Projects in active development

**Key differences:**
- Much higher weight on recent commits (25% vs 15%)
- Expects daily commits for excellent score
- Penalises commits older than 30 days heavily
- Expects frequent releases (every 2-4 weeks)

### Stable Infrastructure

Optimised for mature, stable projects. Values documentation, testing, and community over rapid changes.

```bash
gh-health check python/cpython --profile stable-infrastructure
```

**Best for:**
- Mature libraries and frameworks
- Infrastructure projects
- Production-critical dependencies
- Enterprise software

**Key differences:**
- Very high weight on documentation (20% vs 15%)
- Lower weight on commit frequency
- Quarterly releases considered excellent
- Community diversity highly valued

### Content Curation

Optimised for repositories that don't produce executable software. Zero weight on releases and CI/CD.

```bash
gh-health check VoltAgent/awesome-claude-code-subagents --profile content-curation
```

**Best for:**
- Awesome lists and curated collections
- Skills and subagents repositories
- Documentation-only repositories
- Configuration examples and templates
- Resource directories

**Key differences:**
- Zero weight on releases (not applicable)
- Minimal weight on CI/CD (2% vs 15%)
- High weight on PR management (20%) - values community contributions
- High weight on contributor diversity (15%)
- Balanced weight on freshness and issue management

## Creating Custom Profiles

Create your own YAML profile:

```yaml
# my-profile.yaml
name: "My Custom Profile"
description: "Tailored for my specific needs"

metrics:
  last_commit:
    weight: 0.20
    thresholds:
      excellent_days: 14
      good_days: 30
      fair_days: 60
      poor_days: 120

  commit_frequency:
    weight: 0.15
    thresholds:
      excellent_per_day: 0.5
      good_per_day: 0.2
      fair_per_day: 0.1

  # ... other metrics
```

Use it:

```bash
gh-health check owner/repo --profile my-profile
```

## Metrics Explained

### Last Commit
How recently the repository was updated. Repositories with recent commits score higher.

### Commit Frequency
Number of commits per day over the last 6 months. Higher frequency indicates active development.

### Issue Management
- **Open/Closed Ratio:** Proportion of open vs closed issues (lower is better)
- **Average Age:** Mean age of currently open issues (lower is better)

### Pull Request Activity
- **Merge Rate:** Percentage of pull requests that get merged (higher is better)
- Indicates healthy collaboration and code review processes

### Contributors
- **Total Contributors:** Number of people contributing to the project
- **Contribution Distribution:** How evenly contributions are spread (less centralisation is better)

### Releases
- **Frequency:** How often new versions are released
- **Recency:** Time since last release

### Stars/Forks Ratio
Indicates repository quality and engagement. Higher ratios suggest the project is valued.

### CI/CD Presence
Checks for continuous integration/deployment configuration (GitHub Actions, GitLab CI, Travis CI, etc.)

### Documentation Quality
Evaluates:
- README presence and length
- LICENCE file
- CONTRIBUTING.md guide
- Examples directory
- Wiki

## Score Interpretation

| Score | Rating | Meaning |
|-------|--------|---------|
| 80-100 | 🟢 Excellent | Very healthy and actively maintained |
| 60-79 | 🟡 Good | Healthy with active maintenance |
| 40-59 | 🟠 Fair | Moderately maintained, some concerns |
| 20-39 | 🔴 Poor | Maintenance concerns, investigate carefully |
| 0-19 | 🔴 Abandoned | Appears unmaintained or abandoned |

## Example Output

### Terminal Output

```
🔍 Analysing torvalds/linux...

┏━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Overall Health Score     ┃
┃                          ┃
┃ 87.3/100                 ┃
┃ Excellent                ┃
┃ Very healthy and         ┃
┃ actively maintained      ┃
┃ repository               ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━┛

Profile: General - Balanced scoring profile suitable for most repositories

┏━━━━━━━━━━━━━━━━━━━┳━━━━━━━┳━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Metric            ┃ Score ┃ Weight┃ Details               ┃
┡━━━━━━━━━━━━━━━━━━━╇━━━━━━━╇━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━┩
│ Last Commit       │  95.0 │   15% │ 2 days ago            │
│ Commit Frequency  │  98.2 │   10% │ 5.23 commits/day      │
│ Issue Management  │  72.3 │   10% │ 1,234 open, avg 45d   │
│ Pull Requests     │  85.0 │   10% │ 78% merge rate        │
│ Contributors      │  92.1 │   10% │ 2,847 total, 12% top  │
│ Releases          │  88.5 │   10% │ 14 days ago           │
│ Stars/Forks       │  75.0 │    5% │ 8.3 (145K ⭐ / 17K 🍴)│
│ CI/CD             │ 100.0 │   15% │ Present ✓             │
│ Documentation     │  95.0 │   15% │ README, LICENSE, ...  │
└───────────────────┴───────┴───────┴───────────────────────┘

📄 Report saved to: linux-health-report.md
```

### Markdown Report

See [examples/sample-outputs](examples/sample-outputs) for sample markdown reports.

## Use Cases

### Evaluating Dependencies

Quickly assess if a library is well-maintained before adding it to your project:

```bash
gh-health check requests/requests
```

### Comparing Alternatives

Compare similar projects side-by-side to choose the best option:

```bash
gh-health compare psf/requests httpx-python/httpx

# Or generate individual reports
gh-health check psf/requests --output requests-report.md
gh-health check httpx-python/httpx --output httpx-report.md
```

### AI Tool Assessment

Evaluate and compare rapidly-evolving AI tools and frameworks:

```bash
# Compare two AI frameworks
gh-health compare langchain-ai/langchain microsoft/autogen --profile fast-moving

# Or check individually
gh-health check langchain-ai/langchain --profile fast-moving
```

### Due Diligence

Generate reports for technical due diligence:

```bash
gh-health check company/critical-dependency \
  --profile stable-infrastructure \
  --output due-diligence-report.md

# Compare against alternatives
gh-health compare company/critical-dependency alternative/library \
  --profile stable-infrastructure \
  --output comparison-report.md
```

## Rate Limits

Without authentication:
- 60 requests per hour
- Usually sufficient for checking a few repositories

With GitHub token:
- 5,000 requests per hour
- Recommended for frequent use

The tool checks rate limits and provides clear error messages if exceeded.

## Requirements

- Python 3.8+
- `requests` - HTTP library
- `rich` - Terminal formatting
- `PyYAML` - Configuration parsing

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Licence

MIT Licence - see [LICENSE](LICENSE) file for details.

## Acknowledgements

- Built with [Rich](https://github.com/Textualize/rich) for beautiful terminal output
- Uses the [GitHub REST API](https://docs.github.com/en/rest)

## FAQ

**Q: Why does my highly-starred project get a low score?**

A: Stars indicate popularity, but health scoring also considers maintenance activity, issue management, documentation, and testing. A popular but unmaintained project will score lower.

**Q: Can I use this for private repositories?**

A: Not currently. The tool is designed for evaluating public repositories only.

**Q: The tool says a repo is "abandoned" but I know it's stable and complete.**

A: Use the `stable-infrastructure` profile, which is more forgiving of infrequent updates for mature projects.

**Q: Can I check multiple repositories at once?**

A: For comparing two repositories, use the `compare` subcommand:

```bash
gh-health compare owner/repo1 owner/repo2
```

For more than two repositories, use a simple shell script:

```bash
for repo in owner/repo1 owner/repo2 owner/repo3; do
  gh-health check "$repo" --output "${repo//\//-}-report.md"
done
```

**Q: How accurate are the scores?**

A: Scores are indicators, not absolute truth. Use them as a starting point for investigation, not the final word. Context matters - always review the detailed metrics.

## Links

- [GitHub Repository](https://github.com/yourusername/github-health-checker)
- [Issue Tracker](https://github.com/yourusername/github-health-checker/issues)
- [PyPI Package](https://pypi.org/project/github-health-checker/)
