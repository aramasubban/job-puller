"""Best-effort employer-career adapters. Never interpret a parse error as zero jobs."""
import json,re,time
from datetime import datetime
from pathlib import PurePosixPath
from urllib.parse import urljoin,urlsplit,unquote
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from bs4 import BeautifulSoup
HEADERS={'User-Agent':'Mozilla/5.0 (compatible; JobSearchTracker/2.0; personal noncommercial daily search)','Accept':'text/html,application/json'}
def get_html(url):
    with urlopen(Request(url,headers=HEADERS),timeout=15) as r:
        if r.status!=200:raise RuntimeError(f'HTTP {r.status}')
        return r.read(3000000).decode('utf-8','replace')
def get_json(url,body=None):
    req=Request(url,data=json.dumps(body).encode() if body is not None else None,headers={**HEADERS,'Content-Type':'application/json','Accept':'application/json'})
    with urlopen(req,timeout=17) as r:return json.load(r)
def _title_from_url(url):
    stem=unquote(PurePosixPath(urlsplit(url).path).name)
    stem=re.sub(r'^\d+[-_]|[-_]\d+$','',stem)
    return ' '.join(w.capitalize() for w in re.sub('[-_]',' ',stem).split())
def extract_links(html,base,fragment):
    soup=BeautifulSoup(html,'html.parser');out={}
    for a in soup.find_all('a',href=True):
        u=urljoin(base,a['href']).split('#')[0]
        if fragment not in urlsplit(u).path or u.rstrip('/')==base.rstrip('/'):continue
        label=a.get_text(' ',strip=True)
        if not label or label.lower() in ('apply','learn more','view details','see full role description'):label=_title_from_url(u)
        if label and u not in out:out[u]=label
    return out
def detail_text(html):
    soup=BeautifulSoup(html,'html.parser')
    for x in soup(['script','style','nav','footer','header']):x.decompose()
    return ' '.join(soup.stripped_strings)[:60000]
def _extract_location(text):
    pats=[r'\bJob Category\b.{0,70}?\bLocation\s+(.{5,110}?)\s+\b(?:Req\.?\s*ID|Job Type|What to Expect)\b',r'\bLocation\s+(.{4,100}?)\s+\b(?:Actions|Role Number|Weekly Hours|Responsibilities|Apply)\b',r'\b(?:locations|Location|place)\s*[:]?\s*((?:US,?\s*CA,?\s*)?(?:Cupertino|Sunnyvale|Fremont|Mountain View|San Jose|San Francisco|Palo Alto|Santa Clara|Menlo Park|San Mateo|Oakland|Berkeley|San Carlos|Redwood City|San Francisco Bay Area|Various Locations within San Francisco Bay Area)[^.;]{0,40})']
    for pat in pats:
        m=re.search(pat,text,re.I)
        if m:return m.group(1).strip(' ,:')
    return ''
def fetch_official_html(src,role_pattern,senior_pattern,noneng_pattern,bay_match):
    names=dict(src.get('job_urls',{}))
    for listing in src.get('list_urls',[]):
        links=extract_links(get_html(listing),listing,src['link_fragment'])
        if not links and not names:raise ValueError('No job links in listing HTML; site may require JavaScript or may have changed')
        names.update(links)
    candidates=[(u,t) for u,t in names.items() if role_pattern.search(t) and not senior_pattern.search(t) and not noneng_pattern.search(t)]
    items=[]
    for url,title in candidates[:50]:
        try:
            html=get_html(url)
            if src.get('title_selector'):
                heading=BeautifulSoup(html,'html.parser').select_one(src['title_selector'])
                if heading:title=heading.get_text(' ',strip=True)
            txt=detail_text(html);location=_extract_location(txt)
            if not location and src.get('location_pattern'):
                # Employer-specific patterns must match the job header, not
                # cities mentioned elsewhere in a description or footer.
                location_text = txt[:1000]
                if src.get('location_selector'):
                    header = BeautifulSoup(html, 'html.parser').select_one(src['location_selector'])
                    location_text = header.get_text(' ', strip=True) if header else ''
                loc_match=re.search(src['location_pattern'],location_text)
                if loc_match:location=loc_match.group(1)
            if not bay_match.search(location):continue
            items.append({'url':url,'title':title,'location':location,'description':txt,'employment':'Unspecified'})
            time.sleep(.12)
        except Exception:continue
    if candidates and not items:raise ValueError('Matching job links found, but no verifiable Bay Area job details')
    return items,{'candidate_links':len(names),'considered':min(50,len(candidates)),'partial':len(candidates)>50}
def fetch_pinpoint(src,role_pattern,senior_pattern,noneng_pattern,bay_match):
    """Read the public endpoint advertised by the employer's Pinpoint board."""
    payload=get_json(src['postings_url'])
    postings=payload.get('data')
    if not isinstance(postings,list):raise ValueError('Unexpected Pinpoint postings response')
    items=[]
    for job in postings:
        url=job.get('url','');title=re.sub(r'\s+',' ',job.get('title','')).strip()
        location=job.get('location',{}).get('name','')
        if not url or '/postings/' not in url:raise ValueError('Pinpoint posting missing public URL')
        # Requirements live outside the introductory description. Preserve
        # section headings so preferred qualifications remain distinguishable.
        description=' '.join(str(job.get(k) or '') for k in ('description','key_responsibilities_header','key_responsibilities','skills_knowledge_expertise_header','skills_knowledge_expertise'))
        items.append(dict(url=url,external_id=url.rstrip('/').split('/')[-1],title=title,location=location,description=description,employment=job.get('employment_type_text','Unspecified'),salary=job.get('compensation','') if job.get('compensation_visible') else ''))
    return items,{'candidate_links':len(postings),'partial':True}

def fetch_workday(src,role_pattern,senior_pattern,noneng_pattern,bay_match):
    base=f"https://{src['host']}/wday/cxs/{src['tenant']}/{src['site']}";jobs={}
    for term in src.get('search_terms',['mechanical']):
        for offset in range(0,20*int(src.get("max_pages",3)),20):
            page=get_json(base+'/jobs',{'appliedFacets':src.get('applied_facets',{}),'limit':20,'offset':offset,'searchText':term})
            listing=page.get('jobPostings',[])
            if not isinstance(listing,list):raise ValueError('Unexpected Workday response')
            for item in listing:
                title=item.get('title','');loc=item.get('locationsText') or (item.get('bulletFields') or [''])[0]
                # Workday may collapse alternative locations to "5 Locations".
                # Inspect those bounded candidates before deciding geography.
                multiple_locations=re.search(r'\b\d+\s+locations?\b',str(loc),re.I)
                if not role_pattern.search(title) or senior_pattern.search(title) or noneng_pattern.search(title) or not (bay_match.search(str(loc)) or multiple_locations):continue
                ext=item.get('externalPath')
                if ext:jobs[ext]={'title':title,'location':str(loc),'url':f"https://{src['host']}/en-US/{src['site']}{ext}",'posted':item.get('postedOn','')}
            if not listing or offset+len(listing)>=page.get('total',0):break
    for path in src.get('detail_paths',[]):
        jobs.setdefault(path,{'title':'','location':'','url':f"https://{src['host']}/en-US/{src['site']}{path}"})
    out=[]
    for path,rec in list(jobs.items())[:int(src.get('max_details',50))]:
        try:
            info=get_json(base+path).get('jobPostingInfo',{})
            if info.get('canApply') is False or info.get('posted') is False:
                continue
            rec['title']=info.get('title') or rec['title'];rec['description']=info.get('jobDescription','');rec['employment']=info.get('timeType','Unspecified')
            # The listing's postedOn is a relative display label. The public
            # detail payload supplies the employer's exact publication day.
            # Never substitute an update timestamp or the observation time.
            start_date=str(info.get('startDate') or '')
            rec['posted']=start_date if re.fullmatch(r'\d{4}-\d{2}-\d{2}',start_date) else ''
            rec['posted_source']='jobPostingInfo.startDate' if rec['posted'] else ''
            rec['external_id']=str(info.get('jobReqId') or path.rstrip('/').split('/')[-1])
            # Some Workday employers publish numeric USD bands without a dollar sign.
            pay_text=BeautifulSoup(rec['description'],'html.parser').get_text(' ',strip=True)
            pay=re.search(r'Annual Salary USD\s*([\d,]+)\s*[-–—]\s*([\d,]+)',pay_text,re.I)
            if pay:rec['salary']=f"${pay.group(1)}–${pay.group(2)} base / year"
            if src.get('salary_pattern'):
                local_pay=re.search(src['salary_pattern'],pay_text,re.I)
                if local_pay:rec['salary']=f"${local_pay.group(1)}–${local_pay.group(2)} base / year (California)"
            locations=[info.get('location') or rec['location']]+info.get('additionalLocations',[])
            rec['location']='; '.join(dict.fromkeys(str(loc) for loc in locations if loc))
            out.append(rec)
        except Exception:continue
    if jobs and not out:raise ValueError('Workday matching jobs found but no job details retrieved')
    limit=int(src.get('max_details',50))
    return out,{'candidate_links':len(jobs),'considered':min(len(jobs),limit),'partial':len(jobs)>limit}

def fetch_workable(src,role_pattern,senior_pattern,noneng_pattern,bay_match):
    """Employer's public Workable widget plus full published job details."""
    slug=src['slug']
    board=get_json('https://apply.workable.com/api/v1/widget/accounts/'+slug)
    postings=board.get('jobs')
    if not isinstance(postings,list):raise ValueError('Workable widget missing jobs')
    out=[]
    for post in postings:
        title=post.get('title','')
        location=', '.join(str(post.get(k) or '') for k in ('city','state','country'))
        if not (_eligible_workable_title(title,role_pattern,senior_pattern,noneng_pattern) and bay_match.search(location)):continue
        ident=str(post.get('shortcode') or '')
        if not ident:continue
        detail=get_json('https://apply.workable.com/api/v2/accounts/'+slug+'/jobs/'+ident)
        if detail.get('state')!='published' or detail.get('isInternal'):continue
        desc=' '.join(label+': '+str(detail.get(k) or '') for k,label in [('description','Responsibilities'),('requirements','Required Qualifications'),('benefits','Benefits')])
        pay=''
        if detail.get('salary_currency_iso_code')=='USD' and detail.get('salary_frequency')=='year' and detail.get('salary_from') and detail.get('salary_to'):
            pay=f"${detail['salary_from']:,}–${detail['salary_to']:,} base / year"
        out.append({'external_id':ident,'url':f'https://apply.workable.com/{slug}/j/{ident}/','title':detail.get('title') or title,'location':location,'description':desc,'employment':'Full-time' if detail.get('type')=='full' else detail.get('type','Unspecified'),'posted':detail.get('published') or '', 'posted_source':'published','salary':pay})
    return out,{'candidate_links':len(postings),'partial':False}

def _eligible_workable_title(title,role,senior,noneng):
    return bool(role.search(title) and not senior.search(title) and not noneng.search(title))


def _amazon_posted_day(value):
    # The public API can emit double spaces, e.g. "December  9, 2026".
    # Normalize the exact official calendar date; relative labels stay unknown.
    value=re.sub(r'\s+',' ',str(value or '')).strip()
    try:return datetime.strptime(value,'%B %d, %Y').date().isoformat()
    except ValueError:return ''

def fetch_amazon(src,role,senior,noneng,bay):
    from urllib.parse import urlencode
    jobs={}; checked=0
    for region in src.get('regions',['California','Washington']):
        for term in src.get('search_terms',['mechanical','hardware development','manufacturing']):
            for offset in range(0,int(src.get('max_pages',3))*100,100):
                query=urlencode({'base_query':term,'offset':offset,'result_limit':100,'country':'USA','region':region})
                page=get_json('https://www.amazon.jobs/en/search.json?'+query)
                listings=page.get('jobs')
                if not isinstance(listings,list):raise ValueError('Amazon search has no jobs array')
                checked+=len(listings)
                for j in listings:
                    title=j.get('title','');locs=[str(j.get('location',''))]
                    for extra in j.get('locations') or []:
                        try:extra=json.loads(extra) if isinstance(extra,str) else extra
                        except (ValueError,TypeError):
                            locs.append(str(extra));continue
                        if isinstance(extra,str):locs.append(extra)
                        if isinstance(extra,dict):locs.append(extra.get('location') or ', '.join(str(extra.get(k) or '') for k in ('city','normalizedStateName','normalizedCountryName')))
                    loc='; '.join(dict.fromkeys(x for x in locs if x))
                    if not role.search(title) or senior.search(title) or noneng.search(title) or not bay.search(loc):continue
                    path=j.get('job_path') or '/en/jobs/'+str(j['id']);match=re.search(r'/jobs/(\d+)',path);ident=match.group(1) if match else str(j['id'])
                    desc='Description '+j.get('description','')+' Basic Qualifications '+j.get('basic_qualifications','')+' Preferred Qualifications '+j.get('preferred_qualifications','')
                    jobs[ident]={'external_id':ident,'title':title,'location':loc,'url':urljoin('https://www.amazon.jobs',path),'description':desc,'employment':'FullTime','posted':_amazon_posted_day(j.get('posted_date','')),'posted_source':'posted_date'}
                if offset+len(listings)>=page.get('hits',0) or not listings:break
    for j in jobs.values():
        if 'Cloud Hardware Development Engineer, AWS - Early Career' in j['title']:
            text=BeautifulSoup(get_html(j['url']),'html.parser').get_text(' ',strip=True)
            m=re.search(r'Cupertino, CA, USA\s*[-–]\s*([\d,]+)\.\d+ USD Annually',text)
            if m:
                pay=int(m.group(1).replace(',',''));j['published_starting_pay']=pay
                j['salary']=f'${pay:,} base / year (Cupertino starting pay; ceiling unlisted)'
    return list(jobs.values()),{'candidate_links':checked,'partial':True}

def fetch_icims(src,role,senior,noneng,bay):
    base=src['careers_url'];names={}
    for number in range(int(src.get('max_pages',6))):
        url=base.rstrip('/')+'/search?ss=1&in_iframe=1&pr='+str(number)
        html=get_html(url);soup=BeautifulSoup(html,'html.parser')
        links={}
        for a in soup.select('a[href]'):
            u=urljoin(url,a['href'])
            if re.search(r'/jobs/\d+/[^/]+/job',u):links[u]=a.get_text(' ',strip=True).removeprefix('Title ')
        if not links:
            if number==0:raise ValueError('iCIMS returned no posting links')
            break
        unseen={u:t for u,t in links.items() if u not in names};names.update(links)
        if not unseen:break
        pageinfo=soup.select_one('.iCIMS_SubHeader_Jobs')
        pages=re.search(r'Page \d+ of (\d+)',pageinfo.get_text(' ',strip=True) if pageinfo else '')
        if pages and number+1>=int(pages.group(1)):break
    for u in src.get('detail_urls',[]):
        names.setdefault(u,_title_from_url(u.rstrip('/').rsplit('/job',1)[0]))
    items=[]
    for u,t in names.items():
        if not role.search(t) or senior.search(t) or noneng.search(t):continue
        try:
            soup=BeautifulSoup(get_html(u),'html.parser')
        except HTTPError as error:
            if error.code in (404,410):continue
            raise
        h=soup.select_one('h1');title=h.get_text(' ',strip=True) if h else t
        text=soup.get_text(' ',strip=True)
        text=re.sub(r'\bDesired\b.*?(?=\bAdditional Information\b|$)','',text,flags=re.S)
        loc=re.search(r'Job Locations\s+(.*?)\s+(?:ID|Category|Type)\b',text)
        if not loc:continue
        location=loc.group(1).replace('US-CA-','')
        if not bay.search(location):continue
        items.append({'external_id':re.search(r'/jobs/(\d+)/',u).group(1),'url':u,'title':title,'location':location,'description':text,'employment':'FullTime' if 'Regular Full-Time' in text else 'Unspecified'})
    return items,{'candidate_links':len(names),'partial':True}



def fetch_smartrecruiters(src,role_pattern,senior_pattern,noneng_pattern,bay_match):
    """Public employer inventory, followed by full qualifications for matching roles."""
    base='https://api.smartrecruiters.com/v1/companies/'+src['slug']+'/postings'
    from http.client import IncompleteRead
    def read(url):
        for attempt in range(2):
            try:return get_json(url)
            except IncompleteRead:
                if attempt:raise
                time.sleep(.75)
    items=[];offset=0;total=None
    while total is None or offset<total:
        page=read(base+'?limit=100&offset='+str(offset))
        posts=page.get('content');total=page.get('totalFound')
        if not isinstance(posts,list) or not isinstance(total,int):
            raise ValueError('Unexpected SmartRecruiters inventory schema')
        if not posts and offset<total:raise ValueError('Truncated SmartRecruiters inventory')
        for post in posts:
            title=post.get('name','');loc=post.get('location',{})
            location=loc.get('fullLocation') or ', '.join(str(loc.get(k) or '') for k in ('city','region','country'))
            if not (role_pattern.search(title) and not senior_pattern.search(title) and not noneng_pattern.search(title) and bay_match.search(location)):continue
            detail=read(base+'/'+str(post['id']))
            if not isinstance(detail.get('jobAd'),dict):raise ValueError('Missing SmartRecruiters job qualifications')
            sections=detail['jobAd'].get('sections',{})
            description=' '.join(str(sections[k].get('title',''))+' '+str(sections[k].get('text','')) for k in ('jobDescription','qualifications','additionalInformation') if isinstance(sections.get(k),dict))
            if not description.strip():raise ValueError('Empty SmartRecruiters job detail')
            items.append(dict(external_id=str(post['id']),url=detail.get('applyUrl') or 'https://jobs.smartrecruiters.com/'+src['slug']+'/'+str(post['id']),title=title,location=location,description=description,employment=(detail.get('typeOfEmployment') or {}).get('label','Unspecified'),posted=detail.get('releasedDate','')))
        offset+=len(posts)
    return items,{'candidate_links':total,'partial':False}
