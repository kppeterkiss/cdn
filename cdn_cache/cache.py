from collections.abc import Callable
from functools import _make_key as functools_make_key, cache, wraps
from cachetools import LRUCache, Cache
from typing import Any

from cdn_cache.reader_writer_lock import ReaderWriterLock


# https://stackoverflow.com/questions/63437599/python-cachetools-stats-and-use-custom-key

#from cachetools.keys import hashkey
#from prometheus_client import Gauge

class CacheStats:
    def __init__(self):
        self.misses=0
        self.hits=0
        self.lock=ReaderWriterLock()
    def reset(self):
        self.lock.acquire_write()
        self.misses=0
        self.hits=0
        self.lock.release_write()
    def inc_hits(self):
        self.lock.acquire_write()
        self.hits+=1
        self.lock.release_write()

    def inc_misses(self):
        self.lock.acquire_write()
        self.misses+=1
        self.lock.release_write()

    def get_hits(self):
        self.lock.acquire_read()
        h=self.hits
        self.lock.release_read()
        return h

    def get_misses(self):
        self.lock.acquire_read()
        m= self.misses
        self.lock.release_read()
        return m
    def get_total(self):
        self.lock.acquire_read()
        s= self.hits+self.misses
        self.lock.release_read()
        return s
    def get_hit_rate(self):
        self.lock.acquire_read()

        r= self.hits/(self.hits+self.misses) if (self.hits+self.misses) else 0

        self.lock.release_read()
        return r



def default_keyfunc(*args: Any, **kwargs: Any) -> int:
    return int(hash(functools_make_key(args=args, kwds=kwargs, typed=False)))



def instrumented_cache(func: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        key = default_keyfunc(*args, **kwargs)
        if  args[0].cache.__contains__(key):
            args[0].cache_stats.inc_hits()
            args[0].cache_lock.acquire_read()
            result = args[0].cache.__getitem__(key)
            args[0].cache_lock.release_read()

        else:
            args[0].cache_stats.inc_misses()
            result = func(*args, **kwargs)
            args[0].cache_lock.acquire_write()
            args[0].cache.__setitem__(key,result)
            args[0].cache_lock.release_write()

        return result

    return wrapper
