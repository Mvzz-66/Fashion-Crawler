from abc import ABC, abstractmethod
from src.models import Listing

class BaseAdapter(ABC):
    """
    Base class for all adapters.
    """
    @abstractmethod
    def fetch_listings(self, query: str, *, sold: bool = False, limit: int  = 50) -> list[Listing]:
        """
        Fetch listings from the platform.
        """
        pass
