"""inf-vein x s-wind frozen SDK (independent of the base inf-vein repo).

All public Client results are integrated by the host inf-vein Fate runtime.
"""

__version__ = "0.1.0rc1"

from .client import Client
from .fate_adapter import FateExecutionError, FateUnavailableError

__all__ = ["Client", "FateUnavailableError", "FateExecutionError", "__version__"]
