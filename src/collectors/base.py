from abc import ABC, abstractmethod
from collections.abc import Iterator


class Collector(ABC):
    """Each fetch returns (row, metrics) pairs in the shared schema."""

    platform: str

    @classmethod
    def configured(cls):
        yield cls()

    @abstractmethod
    def fetch_account(self) -> tuple[dict, dict]: ...

    @abstractmethod
    def fetch_posts(self) -> Iterator[tuple[dict, dict]]: ...

    @abstractmethod
    def fetch_comments(self, post_id: str) -> Iterator[tuple[dict, dict]]: ...
