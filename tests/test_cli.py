"""Tests for CLI functionality"""
import unittest
from gh_health.cli import parse_repo_identifier


class TestCLI(unittest.TestCase):
    """Test CLI parsing and utilities."""

    def test_parse_repo_identifier_owner_slash_repo(self):
        """Test parsing owner/repo format."""
        owner, repo = parse_repo_identifier("owner/repo")
        self.assertEqual(owner, "owner")
        self.assertEqual(repo, "repo")

    def test_parse_repo_identifier_https_url(self):
        """Test parsing HTTPS GitHub URL."""
        owner, repo = parse_repo_identifier("https://github.com/owner/repo")
        self.assertEqual(owner, "owner")
        self.assertEqual(repo, "repo")

    def test_parse_repo_identifier_with_git_suffix(self):
        """Test parsing URL with .git suffix."""
        owner, repo = parse_repo_identifier("https://github.com/owner/repo.git")
        self.assertEqual(owner, "owner")
        self.assertEqual(repo, "repo")

    def test_parse_repo_identifier_with_trailing_slash(self):
        """Test parsing URL with trailing slash."""
        owner, repo = parse_repo_identifier("https://github.com/owner/repo/")
        self.assertEqual(owner, "owner")
        self.assertEqual(repo, "repo")

    def test_parse_repo_identifier_invalid(self):
        """Test parsing invalid identifier."""
        with self.assertRaises(ValueError):
            parse_repo_identifier("invalid")

    def test_parse_repo_identifier_invalid_url(self):
        """Test parsing invalid URL."""
        with self.assertRaises(ValueError):
            parse_repo_identifier("https://gitlab.com/owner/repo")


    def test_check_subcommand_parser(self):
        """Test that check subcommand parses correctly."""
        from gh_health.cli import create_parser
        parser = create_parser()
        args = parser.parse_args(['check', 'owner/repo'])
        self.assertEqual(args.command, 'check')
        self.assertEqual(args.repository, 'owner/repo')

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


if __name__ == '__main__':
    unittest.main()
