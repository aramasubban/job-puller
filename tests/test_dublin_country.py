import unittest
from src.puller import job_regions

class DublinCountry(unittest.TestCase):
    def test_irish_dublin_is_not_california(self):
        self.assertEqual(job_regions('Dublin, Dublin, Ireland'), [])

    def test_california_dublin_remains_bay_area(self):
        self.assertIn('Bay Area', job_regions('Dublin, California, United States'))
