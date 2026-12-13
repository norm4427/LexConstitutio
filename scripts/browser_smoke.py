"""Run browser smoke tests against a local Lex Constitutio preview."""

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
import unittest
from urllib.parse import parse_qs, urlsplit

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


ARTICLE = "The Original Meaning of the Commerce Clause"
QUERY = f'"{ARTICLE}"'
CASE_PATH = "#/case/2021/19-1392"
CASE_NAME = "Dobbs v. Jackson Women's Health Organization"
BOOK_PATH = "#/library/book/common-sense"
DOCS = Path(__file__).resolve().parents[1] / "docs"


class PreviewHandler(SimpleHTTPRequestHandler):
    def log_request(self, code="-", size="-"):
        if str(code).startswith(("4", "5")):
            super().log_request(code, size)


class BrowserSmoke(unittest.TestCase):
    def start_browser(self, width, height):
        options = Options()
        options.add_argument("-headless")
        options.enable_bidi = True
        # Keep the suite independent of remote fonts, Oyez, and other external hosts.
        options.set_preference("network.proxy.type", 1)
        options.set_preference("network.proxy.http", "127.0.0.1")
        options.set_preference("network.proxy.http_port", 1)
        options.set_preference("network.proxy.share_proxy_settings", True)
        options.set_preference("network.proxy.no_proxies_on", "localhost, 127.0.0.1")
        self.browser = webdriver.Firefox(options=options, service=Service(executable_path=self.geckodriver))
        self.addCleanup(self.browser.quit)
        self.browser.set_page_load_timeout(30)
        self.browser.browsing_context.set_viewport(
            context=self.browser.current_window_handle, viewport={"width": width, "height": height}
        )
        self.wait = WebDriverWait(self.browser, 15)

    def visible(self, selector):
        return self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, selector)), selector)

    def click(self, selector):
        element = self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, selector)), selector)
        # Center controls in scrollable panels so sticky bars do not cover them.
        self.browser.execute_script("arguments[0].scrollIntoView({block:'center', inline:'center'})", element)
        element.click()

    def open(self, fragment):
        self.browser.get(self.base_url + fragment)

    def test_desktop(self):
        self.run_flows(1440, 900)

    def test_mobile(self):
        self.run_flows(390, 844)

    def run_flows(self, width, height):
        self.start_browser(width, height)
        self.open("#/")
        self.assertEqual(self.browser.execute_script("return [innerWidth, innerHeight]"), [width, height])
        for flow in (self.search_and_save, self.case_authorities, self.reader, self.navigation):
            with self.subTest(flow=flow.__name__):
                flow()

    def search_and_save(self):
        self.open("#/")
        self.assertEqual(self.visible("#saved-count").text, "0")
        self.visible("#topsearch-input").send_keys(QUERY, Keys.ENTER)
        articles_tab = '#app [aria-label="Result type"] a[href$="type=articles"]'
        self.visible(articles_tab)
        self.assertEqual(parse_qs(urlsplit(self.browser.current_url.split("#", 1)[1]).query)["q"], [QUERY])
        self.click(articles_tab)
        self.visible('#app [data-clear="q"]')

        result = (By.XPATH, "//main//article[.//h3/a[normalize-space(.) = '%s']]" % ARTICLE)
        article = self.wait.until(EC.visibility_of_element_located(result), ARTICLE)
        bookmark = article.find_element(By.CSS_SELECTOR, ".save-btn")
        item_id = self.browser.execute_script("return CSS.escape(arguments[0].dataset.id)", bookmark)
        saved_button = f'#app .save-btn[data-id="{item_id}"]'
        self.click(saved_button)
        self.visible(saved_button + ".on")
        self.click("#ss-save")
        self.visible('#ss-save[aria-pressed="true"]')
        self.assertEqual(self.visible("#saved-count").text, "1")

        self.browser.refresh()
        self.visible(saved_button + ".on")
        self.visible('#ss-save[aria-pressed="true"]')
        self.click('.topactions [data-nav="saved"]')
        self.assertEqual(self.visible("#app h1").text, "My list")
        self.visible(saved_button + ".on")
        self.assertEqual(self.wait.until(EC.visibility_of_element_located(result)).find_element(
            By.CSS_SELECTOR, "h3 a"
        ).text, ARTICLE)
        self.assertIn(QUERY, self.visible("#app .ss-list a").text)
        self.click("#app .ss-list a")
        self.visible('#ss-save[aria-pressed="true"]')

    def case_authorities(self):
        self.browser.get("about:blank")
        self.open(CASE_PATH)
        self.assertEqual(self.visible("#case-article h1").text, CASE_NAME)
        self.visible('#case-article [data-panel=""]')
        authorities = '#case-article [data-panel="authorities"]'
        self.click('.case-tabs [data-tab="authorities"]')
        self.visible(authorities + " .au-card h3")
        self.assertTrue(self.browser.current_url.endswith(CASE_PATH + "?tab=authorities"))

        self.browser.get("about:blank")
        self.open(CASE_PATH + "?tab=authorities")
        self.assertEqual(self.visible("#case-article h1").text, CASE_NAME)
        self.visible('.case-tabs [data-tab="authorities"].on')
        self.visible(authorities + " .au-briefs a")
        self.click('.case-tabs [data-tab=""]')
        self.visible('#case-article [data-panel=""]')
        self.assertFalse(self.browser.find_element(By.CSS_SELECTOR, authorities).is_displayed())

    def reader(self):
        self.open(BOOK_PATH)
        self.assertEqual(self.visible("#app h1").text, "Common Sense")
        self.click(".bk-actions a.btn-primary")
        self.visible(".bk-text p")
        self.click("#bk-toc-btn")
        self.click(f'#bk-drawer a[href="{BOOK_PATH}/2"]')
        self.wait.until(lambda browser: browser.current_url.endswith(BOOK_PATH + "/2"))
        paragraph = self.visible(".bk-text p")
        self.assertIn("Part 2 of", self.visible(".bk-chead span").get_property("textContent"))
        self.assertTrue(paragraph.text.strip())
        font_size = float(paragraph.value_of_css_property("font-size").removesuffix("px"))
        self.click('.bk-tools [aria-label="Larger text"]')
        larger_size = paragraph.value_of_css_property("font-size")
        self.assertGreater(float(larger_size.removesuffix("px")), font_size)
        self.browser.refresh()
        self.assertEqual(self.visible(".bk-text p").value_of_css_property("font-size"), larger_size)
        self.open(BOOK_PATH)
        self.assertTrue(self.visible(".bk-actions a.btn-primary").get_attribute("href").endswith(BOOK_PATH + "/2"))

    def navigation(self):
        self.open("#/")
        self.click('.topnav [data-nav="quiz"]')
        self.visible(".learn-head h1")
        self.click('.learn-opts a[href="#/guide"]')
        self.wait.until(EC.url_contains("#/guide"))
        self.visible("#app a[href^='#/guide/']")
        self.browser.back()
        self.visible(".learn-head h1")
        self.browser.forward()
        self.visible("#app a[href^='#/guide/']")
        self.click("header a.brand")
        self.visible("#bigsearch-input")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", help="use an existing local preview instead of starting one")
    parser.add_argument("--geckodriver", default=os.environ.get("SE_GECKODRIVER"))
    args = parser.parse_args()
    BrowserSmoke.geckodriver = args.geckodriver
    if args.base_url:
        url = urlsplit(args.base_url)
        if url.scheme != "http" or url.hostname not in {"localhost", "127.0.0.1"} or url.query or url.fragment:
            parser.error("--base-url must be a local HTTP preview URL without a query or fragment")
        BrowserSmoke.base_url = args.base_url.rstrip("/") + "/"
        unittest.main(argv=[__file__], verbosity=2)

    handler = partial(PreviewHandler, directory=str(DOCS))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as preview:
        BrowserSmoke.base_url = f"http://127.0.0.1:{preview.server_port}/"
        worker = Thread(target=preview.serve_forever, daemon=True)
        worker.start()
        try:
            unittest.main(argv=[__file__], verbosity=2)
        finally:
            preview.shutdown()
            worker.join()


if __name__ == "__main__":
    main()
