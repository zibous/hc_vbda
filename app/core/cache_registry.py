# app/core/cache_registry.py

from app.core.cache import Cache
from app.core.config import DASHBOARD_CACHE_TTL_MINUTES

dashboard_cache = Cache(DASHBOARD_CACHE_TTL_MINUTES)

