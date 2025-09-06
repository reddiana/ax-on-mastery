"""
Word Filter Policy implementation.
"""

from typing import List

from .policy import Policy


class WordFilterPolicy(Policy):
    """
    6. Word Filter Policy
    A policy that checks for specific forbidden keywords in the text.
    """
    def __init__(self, forbidden_keywords: List[str] = None, **kwargs):
        self.forbidden_keywords = forbidden_keywords or []
        super().__init__(**kwargs)

    def _setup_guard(self):
        # TODO: Implement word filter guard setup
        pass