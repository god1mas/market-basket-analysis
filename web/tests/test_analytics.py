import unittest

from app import create_app


class AnalyticsTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.client = cls.app.test_client()

    @classmethod
    def tearDownClass(cls):
        cls.app.extensions["mongo_client"].close()

    def test_overview_metrics(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)

        for value in [b"19,773", b"3,799", b"143", b"14", b"522,540"]:
            self.assertIn(value, response.data)

    def test_overview_charts(self):
        response = self.client.get("/")

        self.assertIn(b'id="monthly-chart"', response.data)
        self.assertIn(b'id="products-chart"', response.data)
        self.assertIn(b'id="chart-data"', response.data)

    def test_strongest_rule(self):
        response = self.client.get("/")

        for value in [
            b"PINK REGENCY TEACUP AND SAUCER",
            b"GREEN REGENCY TEACUP AND SAUCER",
            b"82.61%",
            b"16.13"
        ]:
            self.assertIn(value, response.data)

    def test_all_eda_analyses(self):
        response = self.client.get("/exploratory-analysis")

        self.assertEqual(response.status_code, 200)

        for key in [
            "top-products",
            "monthly-transactions",
            "country-transactions",
            "basket-distribution",
            "top-revenue-products"
        ]:
            self.assertIn(
                f'id="chart-{key}"'.encode(),
                response.data
            )

        self.assertEqual(response.data.count(b"<canvas"), 5)
        self.assertEqual(response.data.count(b"<table>"), 5)

    def test_chart_assets(self):
        for path in [
            "/static/vendor/chart.umd.js",
            "/static/js/analytics.js"
        ]:
            response = self.client.get(path)

            self.assertEqual(response.status_code, 200)
            self.assertGreater(len(response.data), 1000)

            response.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
