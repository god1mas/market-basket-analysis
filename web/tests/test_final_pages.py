import json
import re
import unittest

from app import create_app


class FinalPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.client = cls.app.test_client()
        cls.db = cls.app.extensions['mongo_database']

    @classmethod
    def tearDownClass(cls):
        cls.app.extensions['mongo_client'].close()

    def test_catalog_and_search(self):
        response = self.client.get('/recommendation')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'3,799 products', response.data)
        self.assertEqual(response.data.count(b'data-catalog-row'), 30)
        for query in ('22698', 'pink regency teacup'):
            response = self.client.get('/recommendation', query_string={'q': query})
            self.assertEqual(response.status_code, 200)
            self.assertIn(b'PINK REGENCY TEACUP AND SAUCER', response.data)
        response = self.client.get('/recommendation', query_string={'q': 'ZZZ-NOT-A-REAL-PRODUCT-999'})
        self.assertIn(b'No products found', response.data)

    def test_literal_search(self):
        response = self.client.get('/recommendation', query_string={'q': '.*'})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b'3,799 results', response.data)

    def test_known_recommendation(self):
        response = self.client.get('/recommendation', query_string={'q': '22698', 'code': '22698'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data.count(b'data-recommendation>'), 2)
        result = response.data.split(b'id="recommendation-results"', 1)[1].split(b'<section class="panel"><h2>Try a Product', 1)[0]
        for value in [b'PINK REGENCY TEACUP AND SAUCER', b'GREEN REGENCY TEACUP AND SAUCER', b'ROSES REGENCY TEACUP AND SAUCER', b'82.61%', b'78.17%', b'16.13', b'14.51']:
            self.assertIn(value, result)
        self.assertLess(result.index(b'GREEN REGENCY'), result.index(b'ROSES REGENCY'))

    def test_no_rule_and_unknown_product(self):
        codes = self.db.association_rules.distinct('antecedent')
        product = self.db.product_catalog.find_one({'_id': {'$nin': codes}})
        self.assertIsNotNone(product)
        response = self.client.get('/recommendation', query_string={'code': product['_id']})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'No association rule found', response.data)
        self.assertNotIn(b'data-recommendation>', response.data)
        response = self.client.get('/recommendation', query_string={'code': 'ZZZ-NOT-A-REAL-PRODUCT-999'})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Product not found', response.data)

    def test_experiment_rows(self):
        response = self.client.get('/experiments')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data.count(b'data-experiment-row'), 10)
        self.assertEqual(response.data.count(b'data-experiment-run'), 30)
        self.assertEqual(response.data.count(b'<canvas'), 4)
        self.assertIn(b'View Raw Runs (30 rows)', response.data)

    def test_experiment_chart_data(self):
        response = self.client.get('/experiments')
        self.assertEqual(response.status_code, 200)
        match = re.search(rb'<script type="application/json" id="experiment-chart-data">(.*?)</script>', response.data, re.S)
        self.assertIsNotNone(match)
        data = json.loads(match.group(1))
        self.assertEqual(data['support']['labels'], ['1%', '2%', '3%', '5%'])
        self.assertEqual(data['support']['itemsets'], [2026, 395, 143, 36])
        self.assertEqual(data['support']['rules'], [888, 58, 14, 0])
        self.assertEqual(data['confidence']['rules'], [20, 14, 4])
        self.assertEqual(data['scale']['labels'], ['25%', '50%', '75%', '100%'])
        self.assertEqual(len(data['scale']['time']), 4)

    def test_about_team_and_source(self):
        response = self.client.get('/about')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data.count(b'data-team-member'), 4)
        names = [b'Dimas Abdus Syukur', b'Ziyad Zakirah Zain', b'M Takhlis Griska Rafi', b'Pniel Alfrado Salakay']
        positions = [response.data.index(name) for name in names]
        self.assertEqual(positions, sorted(positions))
        self.assertIn(b'10.24432/C5BW33', response.data)
        self.assertIn(b'CC BY 4.0', response.data)

    def test_final_assets(self):
        for path in ['/static/css/final.css', '/static/js/experiments.js', '/static/vendor/chart.umd.js']:
            with self.client.get(path) as response:
                self.assertEqual(response.status_code, 200)
                self.assertGreater(len(response.data), 1000)

    def test_no_placeholder_on_all_routes(self):
        for route in ['/', '/exploratory-analysis', '/frequent-itemsets', '/association-rules', '/recommendation', '/experiments', '/about']:
            with self.subTest(route=route):
                response = self.client.get(route)
                self.assertEqual(response.status_code, 200)
                self.assertNotIn(b'Konten halaman ini sedang dalam tahap implementasi.', response.data)
                self.assertIn(b'aria-current="page"', response.data)
                self.assertIn(b'/static/css/final.css', response.data)


if __name__ == '__main__':
    unittest.main(verbosity=2)
