import unittest

from app import create_app


class PatternTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.client = cls.app.test_client()

    @classmethod
    def tearDownClass(cls):
        cls.app.extensions["mongo_client"].close()

    def test_frequent_itemsets(self):
        response = self.client.get("/frequent-itemsets")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data.count(b"data-pattern-row"),
            143
        )

        self.assertIn(b"85123A", response.data)
        self.assertIn(b"2,265", response.data)
        self.assertIn(b"11.46%", response.data)

    def test_association_rules(self):
        response = self.client.get("/association-rules")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data.count(b"data-pattern-row"),
            14
        )

        for value in [
            b"PINK REGENCY TEACUP AND SAUCER",
            b"GREEN REGENCY TEACUP AND SAUCER",
            b"82.61%",
            b"16.13"
        ]:
            self.assertIn(value, response.data)

    def test_itemset_controls(self):
        response = self.client.get("/frequent-itemsets")

        for control in [
            b'id="pattern-search"',
            b'id="size-filter"',
            b'id="support-filter"',
            b'id="pattern-sort"',
            b'id="reset-filters"'
        ]:
            self.assertIn(control, response.data)

    def test_rule_controls(self):
        response = self.client.get("/association-rules")

        for control in [
            b'id="pattern-search"',
            b'id="confidence-filter"',
            b'id="lift-filter"',
            b'id="page-size"',
            b'id="previous-page"',
            b'id="next-page"'
        ]:
            self.assertIn(control, response.data)

    def test_pattern_assets(self):
        for path in [
            "/static/css/patterns.css",
            "/static/js/patterns.js"
        ]:
            response = self.client.get(path)

            self.assertEqual(response.status_code, 200)
            self.assertGreater(len(response.data), 1000)

            response.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
