from playwright.sync_api import Page
from .base_page import BasePage


class ExamplePage(BasePage):
    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_httpbin_get(self) -> None:
        self.goto("https://httpbin.org/get?foo=bar&baz=qux")
