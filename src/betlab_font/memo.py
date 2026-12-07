"""A per-process cache that can also take values computed in another process (build.fill_kern_tables)."""
import functools


def cache(fn):
    """functools.cache for a pure function, plus `seed(value, *args, **kwargs)`, which stores a value computed elsewhere
    (another process running the same function on the same arguments) as if this process had computed it, and
    `cached(*args, **kwargs)`. Arguments make the key as in functools.cache: f(1, b=2) and f(1, 2) are separate
    entries, so a value is seeded with the arguments written the way its callers write them."""
    store = {}

    def key(args, kwargs):
        return args, tuple(kwargs.items())

    @functools.wraps(fn)
    def cached_fn(*args, **kwargs):
        k = key(args, kwargs)
        if k not in store:
            store[k] = fn(*args, **kwargs)
        return store[k]

    def seed(value, /, *args, **kwargs):
        store.setdefault(key(args, kwargs), value)

    cached_fn.seed = seed
    cached_fn.cached = lambda *args, **kwargs: key(args, kwargs) in store
    cached_fn.cache_clear = store.clear
    return cached_fn
