from collections.abc import Callable
from functools import _make_key as functools_make_key, cache, wraps
from cachetools import LRUCache, Cache
from typing import Any

# https://stackoverflow.com/questions/63437599/python-cachetools-stats-and-use-custom-key

#from cachetools.keys import hashkey
#from prometheus_client import Gauge

class CacheStats:
    misses=0
    hits=0

def default_keyfunc(*args: Any, **kwargs: Any) -> int:
    return int(hash(functools_make_key(args=args, kwds=kwargs, typed=False)))



def instrumented_cache(func: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        key = default_keyfunc(*args, **kwargs)
        if  args[0].cache.__contains__(key):
            args[0].cache_stats.hits+=1
            result = args[0].cache.__getitem__(key)
        else:
            args[0].cache_stats.misses+=1
            result = func(*args, **kwargs)
            args[0].cache.__setitem__(key,result)
        return result

    return wrapper
