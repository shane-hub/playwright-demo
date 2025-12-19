import pytest
from ui.pages.example_page import ExamplePage


@pytest.mark.ui
def test_example_httpbin(page, network_recorder):
    p = ExamplePage(page)
    p.open_httpbin_get()
    assert page.url.startswith("https://httpbin.org/get")
    assert len(network_recorder.records) >= 1
