import pytest

from betlab_font import build


@pytest.fixture(scope="session")
def built(tmp_path_factory):
    """The variable font, built once per test session: path of the WOFF2 (the TTF sits beside it)."""
    return build.build_variable(tmp_path_factory.mktemp("font"))
