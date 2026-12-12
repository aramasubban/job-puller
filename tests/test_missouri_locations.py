import unittest
from src.puller import job_regions

class MissouriLocations(unittest.TestCase):
    def test_berkeley_missouri_is_not_california(self):
        self.assertEqual(job_regions("USA - Berkeley, MO"), [])
    def test_berkeley_california_still_matches(self):
        self.assertIn("Bay Area", job_regions("USA - Berkeley, CA"))
    def test_valid_alternative_location_is_retained(self):
        self.assertIn("LA", job_regions("USA - Berkeley, MO; USA - El Segundo, CA"))
