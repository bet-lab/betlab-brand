import pytest

from betlab_font import build, memo


def test_seeded_value_is_returned_without_computing():
    calls = []

    @memo.cache
    def f(a, b=0):
        calls.append((a, b))
        return a + b

    f.seed(10, 1, b=2)
    assert f.cached(1, b=2) and not f.cached(1, 2)  # keyed as written, like functools.cache
    assert f(1, b=2) == 10 and calls == []
    assert f(1, 2) == 3 and calls == [(1, 2)]
    f.seed(99, 1, 2)  # a value already here stays
    assert f(1, 2) == 3


@pytest.mark.parametrize("env,expected", [({"BETLAB_FONT_JOBS": "3"}, 3), ({"BETLAB_FONT_JOBS": "0"}, 1),
                                          ({"PYTEST_XDIST_WORKER": "gw0"}, 1),
                                          ({"PYTEST_XDIST_WORKER": "gw0", "BETLAB_FONT_JOBS": "2"}, 2)])
def test_kern_table_workers(monkeypatch, env, expected):
    """fill_kern_tables' worker count: BETLAB_FONT_JOBS when set; inside a pytest-xdist worker none (serial)."""
    for name in ("BETLAB_FONT_JOBS", "PYTEST_XDIST_WORKER"):
        monkeypatch.delenv(name, raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    assert build._jobs() == expected
