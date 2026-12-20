import unittest,json,tempfile,os
from unittest.mock import patch
from src import puller
from src.candidate_matching import candidate_score
class ExpandedSearch(unittest.TestCase):
 def test_five_year_stretch_allowed_six_excluded(self):
  def j(n):return dict(title='Mechanical Engineer',company='Example',location='San Francisco, CA',description=f'Required Qualifications {n}+ years of experience in mechanical engineering.')
  with patch.object(puller,'MAX_REQUIRED_YEARS',5):
   self.assertFalse(puller.exclusion_reasons(j(5)))
   self.assertTrue(any('6+' in r for r in puller.exclusion_reasons(j(6))))
 def test_california_and_nyc(self):
  with patch.object(puller,'EXPANDED_SCOPE',True):
   for loc in ['New York, New York, United States','New York, NY','US, NY, New York','Brooklyn, NY']:self.assertIn('NYC',puller.job_regions(loc))
   self.assertIn('Other CA',puller.job_regions('San Diego, California'))
   self.assertFalse(puller.job_regions('San Jose, Costa Rica'))
   self.assertNotIn('NYC',puller.job_regions('Albany, NY'))
 def test_five_year_evidence_score_keeps_honest_stretch(self):
  p={'version':'test','max_required_years':5,'general_engineering_years':1,'domains':[{'pattern':'Mechanical','points':22,'evidence':'Mechanical design'}],'duties':[{'pattern':'mechanical','evidence':'Design'},{'pattern':'fixtures','evidence':'Fixtures'},{'pattern':'prototyping','evidence':'Prototypes'}],'tools':{'supported':'CAD|Python','not_demonstrated':'Verilog'}}
  with tempfile.NamedTemporaryFile(mode='w',suffix='.json',delete=False) as f:json.dump(p,f);name=f.name
  try:
   score=candidate_score({'title':'Mechanical Engineer'},'Responsibilities mechanical design, fixtures and prototyping in CAD. Required Qualifications 5+ years of experience.',{'fit_score':29,'match_gaps':['5+ years required']},name)
   self.assertGreaterEqual(score['fit_score'],50);self.assertLessEqual(score['fit_score'],69)
   self.assertTrue(any('1 years' in g for g in score['match_gaps']))
  finally:os.unlink(name)

 def test_standalone_nice_to_have_is_not_minimum(self):
  text='Basic Qualifications: 1 + years of professional experience. Nice to Have: Masters degree. 8+ years of experience designing mechanical hardware.'
  self.assertEqual(puller.required_experience_years(text),1)
 def test_safety_compliance_not_manufacturing_engineering(self):
  self.assertTrue(puller.exclusion_reasons(dict(title='Safety Specialist, Amazon Manufacturing Services',company='Example',location='Seattle, WA',description='Conduct OSHA safety audits and environmental compliance.')))

 def clearance_score(self,qualifications):
  p={'version':'test-clearance','active_clearance':False,'domains':[{'pattern':'Mechanical','points':22,'evidence':'Design'}],'duties':[{'pattern':'mechanical','evidence':'Mechanical'},{'pattern':'fixtures','evidence':'Fixtures'},{'pattern':'prototyping','evidence':'Prototypes'}],'tools':{'supported':'CAD','not_demonstrated':'Verilog'}}
  with tempfile.NamedTemporaryFile(mode='w',suffix='.json',delete=False) as f:json.dump(p,f);name=f.name
  try:return candidate_score({'title':'Mechanical Test Engineer'},'Responsibilities mechanical design, fixtures and prototyping in CAD. Required Qualifications: '+qualifications,{'fit_score':90,'match_gaps':[]},name)['fit_score']
  finally:os.unlink(name)
 def test_current_active_ts_sci_is_hard_gate(self):
  self.assertLess(self.clearance_score('Current, active TS/SCI US Government Security Clearance.'),50)
 def test_currently_possesses_is_hard_gate(self):
  self.assertLess(self.clearance_score('Currently possesses an active U.S. Secret security clearance.'),50)
 def test_ability_to_obtain_is_not_current_clearance(self):
  self.assertGreaterEqual(self.clearance_score('Eligible to obtain and maintain an active U.S. Secret security clearance.'),50)
 def clearance_policy_score(self,qualifications):
  p={'version':'test-policy','active_clearance':False,'domains':[{'pattern':'Mechanical','points':22,'evidence':'Mechanical hardware'}],'duties':[{'pattern':'mechanical','evidence':'Design'},{'pattern':'fixtures','evidence':'Fixtures'},{'pattern':'prototyping','evidence':'Prototypes'}],'tools':{'supported':'CAD|Python','not_demonstrated':'Verilog'}}
  with tempfile.NamedTemporaryFile(mode='w',suffix='.json',delete=False) as f:json.dump(p,f);name=f.name
  try:return candidate_score({'title':'Mechanical Engineer'},'Responsibilities mechanical design, fixtures and prototyping in CAD. '+qualifications,{'fit_score':90,'match_gaps':[]},name)
  finally:os.unlink(name)
 def test_current_active_clearance_is_hard_gate(self):
  self.assertLess(self.clearance_policy_score('Required Qualifications: Current, active TS/SCI US Government Security Clearance. Preferred Qualifications: aerospace testing.')['fit_score'],50)
 def test_currently_possesses_clearance_is_hard_gate(self):
  self.assertLess(self.clearance_policy_score('Required Qualifications: Currently possesses and is able to maintain an active U.S. Secret security clearance. Preferred Qualifications: aerospace testing.')['fit_score'],50)
 def test_obtainable_clearance_is_not_current_clearance(self):
  self.assertGreaterEqual(self.clearance_policy_score('Required Qualifications: Eligible to obtain and maintain an active U.S. Secret security clearance. Preferred Qualifications: currently possesses clearance.')['fit_score'],50)
