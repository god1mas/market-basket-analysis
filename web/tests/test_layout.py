import unittest

from app import create_app


class LayoutTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.client = cls.app.test_client()

    @classmethod
    def tearDownClass(cls):
        cls.app.extensions["mongo_client"].close()

    def test_all_page_routes(self):
        routes = [
            "/",
            "/exploratory-analysis",
            "/frequent-itemsets",
            "/association-rules",
            "/recommendation",
            "/experiments",
            "/about"
        ]

        for route in routes:
            with self.subTest(route=route):
                response = self.client.get(route)

                self.assertEqual(response.status_code, 200)
                self.assertIn(b"BasketInsight", response.data)
                self.assertIn(b'aria-current="page"', response.data)

    def test_static_assets(self):
        for path in [
            "/static/css/style.css",
            "/static/js/main.js",
            "/static/images/logo.svg"
        ]:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                response.close()

    def test_shared_layout(self):
        response = self.client.get("/")

        for element in [
            b'class="sidebar"',
            b'class="topbar"',
            b'class="main-content"',
            b'class="main-footer"',
            b'id="database-status"'
        ]:
            self.assertIn(element, response.data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
