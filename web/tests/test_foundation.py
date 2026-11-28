import unittest

from app import create_app


class FoundationTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.client = cls.app.test_client()

    @classmethod
    def tearDownClass(cls):
        cls.app.extensions["mongo_client"].close()

    def test_homepage(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"BasketInsight", response.data)

    def test_database_connection(self):
        response = self.client.get("/api/health")

        self.assertEqual(response.status_code, 200)

        data = response.get_json()

        self.assertEqual(data["status"], "PASS")
        self.assertEqual(data["connection"], "connected")

    def test_research_overview(self):
        response = self.client.get("/api/overview")

        self.assertEqual(response.status_code, 200)

        result = response.get_json()

        self.assertEqual(result["status"], "PASS")

        data = result["data"]
        eda = data["eda_overview"]
        fpgrowth = data["fpgrowth_summary"]
        cleaning = data["cleaning_summary"]

        self.assertEqual(eda["total_transactions"], 19773)
        self.assertEqual(eda["total_products"], 3799)
        self.assertEqual(cleaning["cleaned_rows"], 522540)
        self.assertEqual(fpgrowth["frequent_itemsets"], 143)
        self.assertEqual(fpgrowth["association_rules"], 14)


if __name__ == "__main__":
    unittest.main(verbosity=2)
