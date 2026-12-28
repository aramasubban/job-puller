import unittest
from src.puller import job_regions

class DublinCountry(unittest.TestCase):
    def test_irish_dublin_is_not_california(self):
        self.assertEqual(job_regions('Dublin, Dublin, Ireland'), [])

    def test_california_dublin_remains_bay_area(self):
        self.assertIn('Bay Area', job_regions('Dublin, California, United States'))

    def test_concord(self):
        self.assertEqual(job_regions('Concord, Ontario, Canada'), [])
        self.assertIn('Bay Area', job_regions('Concord, CA'))

    def test_hardware_titles(self):
        from src.puller import ROLE_PATTERN
        for title in ['Engineer II, Manufacturing', 'Engineer, Validation', 'R&D Engineer', 'Sustaining Engineer']:
            self.assertRegex(title, ROLE_PATTERN)

    def test_apple_calendar_dates(self):
        from src.puller import apple_posted_day
        self.assertEqual(apple_posted_day('Dec 23, 2026'), '2026-12-23')
        self.assertEqual(apple_posted_day('Yesterday'), 'Yesterday')
