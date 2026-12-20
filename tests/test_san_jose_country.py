import unittest
from src.puller import job_regions

class SanJoseCountryTests(unittest.TestCase):
    def test_costa_rica_is_not_california(self):
        self.assertEqual(job_regions('Costa Rica, San Jose'), [])
        self.assertEqual(job_regions('San Jose, CA, USA'), ['Bay Area'])
        self.assertEqual(job_regions('Costa Rica, San Jose; Fremont, CA'), ['Bay Area'])
