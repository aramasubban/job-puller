import unittest
from unittest.mock import patch
from src.direct_employers import fetch_official_html
from src.puller import ROLE_PATTERN,SENIOR,NON_ENGINEERING,TARGET_AREA
class PinnedOfficialPosting(unittest.TestCase):
 def test_pinned_url_needs_live_full_description(self):
  cfg={'list_urls':[],'job_urls':{'https://employer.test/jobs/123':'Manufacturing Process Engineer'},'location_pattern':r'(San Francisco, CA)','title_selector':'h1'}
  html='<h1>Manufacturing Process Engineer</h1><p>San Francisco, CA</p><p>Responsibilities: mechanical design, fixtures and manufacturing validation.</p>'
  with patch('src.direct_employers.get_html',return_value=html):
   rows,detail=fetch_official_html(cfg,ROLE_PATTERN,SENIOR,NON_ENGINEERING,TARGET_AREA)
  self.assertEqual(len(rows),1);self.assertIn('Responsibilities',rows[0]['description'])
