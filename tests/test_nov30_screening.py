import unittest
from src.puller import required_experience_years, exclusion_reasons
class FullDetailsScreening(unittest.TestCase):
 def job(self,title,description):
  return {'title':title,'description':description,'company':'Example','location':'San Francisco, CA'}
 def test_possessive_years(self):
  self.assertEqual(required_experience_years('Required Qualifications 5+ years’ experience performing mechanical design. Preferred Qualifications 9+ years of experience.'),5)
 def test_connecting_equipment_years(self):
  self.assertEqual(required_experience_years('5+ years connecting production manufacturing equipment to software systems.'),5)
 def test_postfixed_years(self):
  self.assertEqual(required_experience_years('Proven experience in controls design, PLC programming and industrial automation (4+ years).'),4)
 def test_temporary_associate(self):
  reasons=exclusion_reasons(self.job('CAD Engineer Associate (Spring 2027)','Associate positions at Astranis typically last for twelve weeks, and are salaried roles designed for new grads.'))
  self.assertTrue(any('Temporary' in r for r in reasons))
 def test_senior_in_full_description(self):
  self.assertTrue(any('Senior role' in r for r in exclusion_reasons(self.job('Mechanical Test Engineer, Ground Systems','The Senior Mechanical Test Engineer leads verification and validation.'))))
 def test_buyer(self):
  self.assertTrue(exclusion_reasons(self.job('Mechanical Buyer','Procure mechanical hardware.')))
 def test_level_four(self):
  self.assertTrue(any('Senior' in r for r in exclusion_reasons(self.job('New Product Manufacturing Engineer IV','Mechanical design and manufacturing.'))))
 def test_required_masters(self):
  self.assertTrue(any('graduate degree' in r for r in exclusion_reasons(self.job('Process Engineer II','Qualifications: Master’s degree in Materials Science.'))))

 def test_masters_equivalent_route_retained(self):
  self.assertFalse(any('graduate degree' in r for r in exclusion_reasons(self.job('Supplier Industrial Engineer','Required Qualifications: Master’s degree in Engineering or equivalent experience. 3 years of relevant experience.'))))

 def test_exact_config_exclusion(self):
  from unittest.mock import patch
  from src.puller import fetch_source, ScreenedJobs
  rows=ScreenedJobs(1)
  rows.append({'id':'ashby:example:123','title':'Mechanical Engineer','location':'San Francisco, CA','source':'ashby:example'})
  with patch('src.puller._fetch_source',return_value=rows):
   result=fetch_source({'excluded_job_ids':{'ashby:example:123':'Verified mandatory specialty requirement'}})
  self.assertEqual(len(result),0)
  self.assertEqual(result.excluded_roles[0]['reasons'],['Verified mandatory specialty requirement'])
 def candidate(self,title,description):
  import json,tempfile,os
  from src.candidate_matching import candidate_score
  profile={'version':'test','domains':[{'pattern':'Engineer','points':22,'evidence':'Fixture engineering'}],'duties':[{'pattern':'mechanical','evidence':'Mechanical hardware'},{'pattern':'fixtures','evidence':'Fixture tests'},{'pattern':'prototyping','evidence':'Prototyping'}],'tools':{'supported':'CAD|Python','not_demonstrated':'Verilog'}}
  with tempfile.NamedTemporaryFile(mode='w',suffix='.json',delete=False) as f:
   json.dump(profile,f);name=f.name
  try:return candidate_score({'title':title},description,{'match_gaps':[],'fit_score':90},name)
  finally:os.unlink(name)
 def test_required_plc_caps_candidate_without_plc_evidence(self):
  d='Responsibilities mechanical design, fixtures, prototyping and CAD. Required Qualifications: Proficiency in PLC programming.'
  self.assertLess(self.candidate('Controls Engineer',d)['fit_score'],50)
 def test_preferred_plc_does_not_become_mandatory(self):
  d='Responsibilities mechanical design, fixtures, prototyping and CAD. Preferred Qualifications: Proficiency in PLC programming.'
  self.assertGreaterEqual(self.candidate('Controls Engineer',d)['fit_score'],50)
 def test_ui_test_is_software(self):
  d='Responsibilities mechanical fixture prototyping and CAD. Validate UI and UX software with Selenium.'
  self.assertLess(self.candidate('UX Test Engineer - New Grad',d)['fit_score'],50)

 def test_preferred_masters_not_required(self):
  self.assertFalse(any('graduate degree' in r for r in exclusion_reasons(self.job('Mechanical Engineer','Required Qualifications: Engineering degree. Preferred Qualifications: Master’s degree in Mechanical Engineering.'))))
