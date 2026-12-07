"""A per-process cache that can also take values computed in another process (build.fill_kern_tables)."""
import functools


def cache(fn):
    """functools.cache for a pure function, plus `seed(value, *args, **kwargs)`, which stores a value computed elsewhere
    (another process running the same function on the same arguments) as if this process had computed it, and
    `cached(*args, **kwargs)`. The key is the arguments as written, compared as tuples: f(1, b=2) and f(1, 2) are
    separate entries (as in functools.cache), so a value is seeded with the arguments written the way its callers write
    them; f(16) and f(16.0) are one entry (functools.cache keeps a lone int argument apart from the float)."""
    store = {}

    def key(args, kwargs):
        return args, tuple(kwargs.items())

    @functools.wraps(fn)
    def cached_fn(*args, **kwargs):
        k = key(args, kwargs)
        try:
            return store[k]
        except KeyError:
            pass
        return store.setdefault(k, fn(*args, **kwargs))

    def seed(value, /, *args, **kwargs):
        store.setdefault(key(args, kwargs), value)

    cached_fn.seed = seed
    cached_fn.cached = lambda *args, **kwargs: key(args, kwargs) in store
    cached_fn.cache_clear = store.clear
    return cached_fn
