"""Backward-compatible import path for the shared DSS results publisher.

New runners MUST import from dstableshots.git_publish.
"""
from .git_publish import git, publish_results

__all__ = ["git", "publish_results"]
