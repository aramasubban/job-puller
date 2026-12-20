import unittest
from src.puller import required_experience_years


class QualificationShorthand(unittest.TestCase):
    def test_engineering_ranges_use_lower_bound(self):
        for phrase in (
            '5–10 years structural/mechanical engineering for space hardware',
            '5–12 years mechanisms design for deployable structures',
            '5 years mechanisms development for flight hardware',
        ):
            self.assertEqual(required_experience_years('Minimum Qualifications ' + phrase), 5)

    def test_company_age_and_preferred_years_are_not_minima(self):
        self.assertEqual(required_experience_years(
            'Founded 12 years ago. Minimum Qualifications Bachelor degree. '
            'Preferred Qualifications 8–12 years mechanisms design.'), 0)
