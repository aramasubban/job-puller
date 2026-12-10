import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from src.direct_employers import fetch_workday, fetch_workable, _amazon_posted_day
from src.enterprise_sources import fetch_tesla
from src.puller import ROLE_PATTERN, SENIOR, NON_ENGINEERING, BAY_AREA
from src.puller import fetch_source, ScreenedJobs

class PublicationEvidenceTest(unittest.TestCase):
    def test_amazon_exact_month_date_with_extra_whitespace(self):
        self.assertEqual(_amazon_posted_day('December  9, 2026'),'2026-12-09')
        self.assertEqual(_amazon_posted_day('Posted Yesterday'),'')

    def test_workday_exact_date_and_stable_requisition(self):
        cfg={'host':'example.wd5.myworkdayjobs.com','tenant':'e','site':'Jobs','max_pages':1}
        listing={'jobPostings':[{'title':'Mechanical Engineer','locationsText':'Fremont, CA','externalPath':'/job/Mechanical_R123','postedOn':'Posted Yesterday'}],'total':1}
        info={'title':'Mechanical Engineer','location':'Fremont, CA','startDate':'2026-12-09','jobReqId':'R123','jobDescription':'Mechanical design and testing','canApply':True}
        with patch('src.direct_employers.get_json',side_effect=[listing,{'jobPostingInfo':info}]):
            out,_=fetch_workday(cfg,ROLE_PATTERN,SENIOR,NON_ENGINEERING,BAY_AREA)
        self.assertEqual(out[0]['posted'],'2026-12-09')
        self.assertEqual(out[0]['external_id'],'R123')

    def test_workday_relative_or_updated_date_does_not_establish_recency(self):
        cfg={'host':'example.wd5.myworkdayjobs.com','tenant':'e','site':'Jobs','max_pages':1}
        listing={'jobPostings':[{'title':'Mechanical Engineer','locationsText':'Fremont, CA','externalPath':'/job/Mechanical_R123','postedOn':'Posted Today'}],'total':1}
        info={'location':'Fremont, CA','updatedAt':'2026-12-10','jobDescription':'Mechanical design and testing'}
        with patch('src.direct_employers.get_json',side_effect=[listing,{'jobPostingInfo':info}]):
            out,_=fetch_workday(cfg,ROLE_PATTERN,SENIOR,NON_ENGINEERING,BAY_AREA)
        self.assertEqual(out[0]['posted'],'')

    def test_workable_requires_published_public_role(self):
        board={'jobs':[{'title':'Test Engineer','shortcode':'ABC','city':'Fremont','state':'California','country':'United States'}]}
        detail={'state':'published','isInternal':False,'title':'Test Engineer','type':'full','published':'2026-12-08T00:00:00Z','requirements':'Test equipment and fixtures'}
        with patch('src.direct_employers.get_json',side_effect=[board,detail]):
            out,_=fetch_workable({'slug':'example'},ROLE_PATTERN,SENIOR,NON_ENGINEERING,BAY_AREA)
        self.assertEqual(out[0]['posted'],detail['published'])
        self.assertEqual(out[0]['external_id'],'ABC')

    def test_tesla_denial_is_explicit_failure(self):
        with patch('src.enterprise_sources._request',side_effect=HTTPError('url',403,'Forbidden',{},None)):
            with self.assertRaisesRegex(RuntimeError,'retain prior records'):
                fetch_tesla({},ROLE_PATTERN,SENIOR,NON_ENGINEERING,BAY_AREA)

    def test_workday_old_slug_exclusion_survives_stable_id(self):
        rows=ScreenedJobs(1)
        rows.append({'id':'workday:example:R123','title':'Mechanical Engineer','location':'Fremont, CA','fit_score':80})
        cfg={'provider':'workday','excluded_job_ids':{'workday:example:Old-Title_R123':'Verified exact-role exclusion'}}
        with patch('src.puller._fetch_source',return_value=rows):out=fetch_source(cfg)
        self.assertEqual(len(out),0)
        self.assertEqual(out.excluded_roles[0]['reasons'],['Verified exact-role exclusion'])
