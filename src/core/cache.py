"""
Persistent Cache Module.
"""

import hashlib
from typing import Callable, Any

from diskcache import Cache

from src.core.settings import g_settings

# diskcache settings
# https://grantjenks.com/docs/diskcache/api.html#constants

g_cache = Cache(
    g_settings.CACHE_DIRECTORY, 
    # limit to 50 MiB
    size_limit=50*1024*1024
)

g_request_cache = Cache(
    g_settings.REQUESTS_CACHE_DIRECTORY, 
    # limit to 50 MiB
    size_limit=50*1024*1024
)


def _full_name(func: Callable) -> str:
    """
    Function's full name. (join together module name and func name)
    """
    return func.__module__ + '.' + func.__name__


def _make_key(*args) -> str:
    key = ":".join(str(a) for a in args)
    return hashlib.md5(key.encode()).hexdigest()


def with_persistent_cache(func: Callable, *args, extra_key: Any = None, **kwargs) -> Any:
    """
    Persistence caches the result of function call.

    :param func: 
    :param args: arguments passed to the function
    :param extra_key: Only as the key of the cache, not passed to the function.
    """
    # refer to `diskcache.core.memoize`
    func_name = _full_name(func)
    key = _make_key(func_name, extra_key, args, kwargs)

    result = g_cache.get(key)
    if result is None:
        result = func(*args, **kwargs)
        g_cache.set(key, result)

    return result


