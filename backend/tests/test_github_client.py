import importlib.util
import pathlib
import unittest

_PATH = pathlib.Path(__file__).resolve().parents[1] / "integrations" / "github_client.py"
_SPEC = importlib.util.spec_from_file_location("jarvis_github", _PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
GitHubClient = _MOD.GitHubClient


class TestGitHubClient(unittest.TestCase):
    def test_format_repo_summary(self):
        raw = {
            "full_name": "sridhar27-tech/Jarvis-version-1-",
            "description": "JARVIS AI assistant",
            "stargazers_count": 42,
            "forks_count": 7,
            "open_issues_count": 3,
            "default_branch": "main",
            "html_url": "https://github.com/sridhar27-tech/Jarvis-version-1-",
        }
        summary = GitHubClient.format_repo_summary(raw)
        self.assertEqual(summary["stars"], 42)
        self.assertEqual(summary["forks"], 7)
        self.assertEqual(summary["default_branch"], "main")


if __name__ == "__main__":
    unittest.main()
