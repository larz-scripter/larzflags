"""larzflags - feature flags with deterministic rollout & targeting. Zero deps.

    from larzflags import FeatureFlags
    flags = FeatureFlags()
    flags.add("beta", percentage=25)
    flags.is_enabled("beta", user="alice")

Part of the Larz stack - https://github.com/larz-scripter/larzflags
"""

from .flags import FeatureFlags, Flag

__version__ = "0.1.0"
__all__ = ["FeatureFlags", "Flag", "__version__"]
