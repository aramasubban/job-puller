"""Evidence-based candidate fit; private profiles are injected at runtime.

Relevance is a prioritization score, never an interview probability. Eligibility
is reported separately. No company prestige, salary or repetition bonuses.
"""
import json
import re
import calendar
from datetime import date
from pathlib import Path
from functools import lru_cache
from src.matching import role_text, has
VERSION = 'evidence-v1'

@lru_cache(maxsize=8)
def load_profile(path):
    p=json.loads(Path(path).read_text())
    if not p.get('domains') or not p.get('duties'):
        raise ValueError('Candidate evidence profile is empty; refusing generic fallback')
    return p

def candidate_score(job, description, baseline, profile_path):
    from src.puller import required_experience_years
    p=load_profile(profile_path)
    core,full=role_text(description)
    title=job.get('title','')
    matches=[d for d in p['duties'] if has(d['pattern'],core)]
    domains=[d for d in p['domains'] if has(d['pattern'],title)]
    domain=max((d['points'] for d in domains),default=8)
    # The share of recognized, transferable responsibilities; require breadth.
    duties=35 if len(matches)>=3 else 29 if len(matches)==2 else 14 if matches else 0
    known=len(set(re.findall(p['tools']['supported'],core,re.I)))
    unknown=sorted(set(re.findall(p['tools']['not_demonstrated'],core,re.I)))
    tools=min(20,14+known*2) if known else 10
    tools=max(0,tools-min(12,4*len(unknown)))
    years=required_experience_years(description)
    max_years=int(p.get("max_required_years",3))
    junior=has(r'new.grad|early.career|entry.level|junior|engineer (?:i|1)\b|\b0\s*[-–—]\s*[1-3]\s+years?\b',title+' '+core)
    if has(r'new grads?.{0,65}(?:welcome|encouraged|considered)|(?:welcome|encourage|consider).{0,50}new grads?',core) and years<=3: years=0;junior=True
    experience=0 if years>max_years else 4 if years>=4 else 10 if years==3 else 13 if years==2 else 17 if years==1 else 20 if junior else 14
    gaps=[]
    if years: gaps.append(f'{years}+ years required; confirm whether internships/projects count')
    else:gaps.append('May 2027 start not confirmed')
    preferred=re.search(r'preferred qualifications[: ]+(.+)',full,re.I)
    if preferred and has(r'\b(?:[2-9]\+? years?|MS degree|master)',preferred.group(1)):
        gaps.append('Preferred graduate degree/industry experience is not fully demonstrated; not a minimum requirement')
    if unknown:gaps.append('Tools/specialties not demonstrated: '+', '.join(unknown))
    safety=[g for g in baseline['match_gaps'] if not any(x in g for x in ['years','Experience/start date','internships','Limited mechanical-duty evidence'])]
    gaps+=safety
    score=min(98,domain+duties+tools+experience)
    # Retain real discipline, degree, start-window and missing-evidence gates.
    if safety and baseline['fit_score']<50:score=min(score,baseline['fit_score'])
    if any('Mixed ME/ECE' in g for g in safety):score=min(score,59)
    if len(matches)<2:score=min(score,49)
    if years>max_years:score=min(score,29)
    elif years>=4:score=min(score,69);gaps.append(f"4–5-year experience stretch; reported general engineering experience: {p.get('general_engineering_years','unconfirmed')} years; specialist tenure not inferred")
    if has(r'electrochemist|cell chemist|cathode formulation',title):score=min(score,39);gaps.append('Specialist battery chemistry is not demonstrated')
    if has(r'\b(?:electrochemistry|cathode formulation|cell chemistry)\b',core):score=max(0,score-12)
    if has(r'embedded',title) and has(r'hardware.in.the.loop|HIL|telematics|CAN',core):
        score=min(score,74);gaps.append('Adjacent embedded/HIL validation; vehicle networks and embedded stack depth not demonstrated')
    if has(r'PCBA|power module',title) and has(r'soldering|encapsulation|power electronics module',core):
        score=min(score,74);gaps.append('Specialist electronics assembly process depth not demonstrated')
    if has(r'Avionics.*Test|Production Test Engineer|Test Automation Engineer.*Hardware.in.the.Loop',title) and has(r'Linux|firmware|oscilloscope|electrical engineering',core):
        score=min(score,49);gaps.append('Specialist avionics/software test infrastructure depth not established')
    if has(r'electrical engineering',core) and not has(r'degree.{0,80}(?:mechanical|mechatronic)|(?:mechanical|mechatronic).{0,30}(?:degree|engineering)',core) and has(r'oscilloscopes?|spectrum analyzers?|logic analyzers?',core):
        score=min(score,39);gaps.append('Electrical test qualification and instrument depth not demonstrated')
    if has(r'\bsoftware\b',title) and has(r'C/C\+\+|C\+\+|firmware|software development',core):
        score=min(score,49);gaps.append('Software/embedded diagnostic depth not demonstrated')
    if has(r'EMC/EMI|EMI/EMC|electromagnetic (?:compatibility|effects)',title):
        score=min(score,39);gaps.append('Specialist electromagnetic compatibility depth not demonstrated')
    if has(r'CFD', ' '.join(unknown)) and has(r'strong|demonstrated|expert|proven',core):
        score=min(score,74);gaps.append('Independent CFD simulation ownership not established')
    if has(r'IC package|chip thermal',title+' '+core):
        score=min(score,74);gaps.append('Specialist IC-package thermal characterization depth not established')
    if has(r'PCBA|electronics|electronic',title) and has(r'SMT|reflow|conformal coating|underfill|electronic assembly',core):
        score=min(score,74);gaps.append('Specialist electronics assembly/process depth not established')
    if has(r'\bSoftware\b', title) and not has(r'hardware.in.the.loop|HIL',title):
        score=min(score,39);gaps.append('Software role outside physical engineering scope')
    if has(r'OTA.*Validation|Sensor Validation',title) and has(r'Computer Science|Computer Engineering|Electrical Engineering',core):
        score=min(score,74);gaps.append('Adjacent embedded/HIL validation: ECU, Linux and vehicle-network depth and ME-degree acceptance need review')
    # Full core requirements distinguish industrial PLC ownership from ROS or
    # fixture integration, and UI testing from physical hardware validation.
    if has(r'\b(?:UX|UI)\s+Test Engineer\b', title):
        score=min(score,39);gaps.append('Software UI/UX testing, outside physical engineering scope')
    if (has(r'controls?|automation', title) and not has(r'PLC',p['tools']['supported'])
            and has(r'PLC.{0,30}programming|(?:proficiency|proficient|strong|hands.on).{0,90}PLC|programmable logic controllers',core)):
        score=min(score,64 if max_years>=5 else 49);gaps.append('Required industrial PLC programming and electrical controls ownership not demonstrated; adjacent automation stretch')
    required_core=re.split(r'preferred qualifications|preferred skills|nice.to.have',core,flags=re.I)[0]
    if p.get('active_clearance') is False and has(r'(?:must|shall|required to) (?:currently )?(?:have|hold|possess).{0,55}(?:active|current).{0,25}(?:clearance|TS/SCI)|(?:active|current).{0,25}(?:secret|TS/SCI|security) clearance (?:is )?required',required_core):
        score=min(score,29);gaps.append('Mandatory existing active clearance unavailable')
    required_section=re.search(r'(?:basic|required|minimum) qualifications[: ]+(.+?)(?=preferred qualifications|pay and benefits|us salary range|$)',full,re.I)
    clearance_text=required_section.group(1) if required_section else required_core
    if p.get('active_clearance') is False:
        for clause in re.finditer(r'current,?\s+active.{0,70}(?:clearance|TS/SCI)|currently\s+possess(?:es)?.{0,60}active.{0,50}clearance',clearance_text,re.I):
            prefix=clearance_text[max(0,clause.start()-80):clause.start()]
            if not has(r'obtain|eligible|ability|able to',prefix):
                score=min(score,29);gaps.append('Mandatory existing active clearance unavailable')
    if p.get('earliest_start'):
        available=date.fromisoformat(p['earliest_start'])
        months={name.lower():i for i,name in enumerate(calendar.month_name) if name}
        for match in re.finditer(r'(?:must|shall|required).{0,65}start.{0,30}(January|February|March|April|May|June|July|August|September|October|November|December)\s+(?:(\d{1,2}),?\s+)?(\d{4})',required_core,re.I):
            month=months[match[1].lower()];year=int(match[3]);day=int(match[2]) if match[2] else calendar.monthrange(year,month)[1]
            if date(year,month,day)<available:
                score=min(score,29);gaps.append('Mandatory start conflicts with reported availability')
    tier='Strong evidence fit' if score>=85 else 'Good evidence fit' if score>=75 else 'Review / stretch' if score>=50 else 'Low fit / eligibility gap'
    components={'domain':domain,'duties':duties,'tools':tools,'experience':experience}
    evidence=[]
    for d in sorted(domains,key=lambda d:-d['points'])[:1]+matches:
        if d['evidence'] not in evidence:evidence.append(d['evidence'])
    if p.get('earliest_start'):gaps=[g.replace('May 2027',p['earliest_start']) for g in gaps]
    reason=tier+' | Evidence: '+'; '.join(evidence[:3])+' | Breakdown: '+', '.join(f'{k} {v}' for k,v in components.items())+' | Checks: '+'; '.join(gaps)
    return dict(fit_score=score,match_reasons=reason,match_version=VERSION,match_tier=tier,match_gaps=gaps,shortlist_eligible=score>=75,match_components=components,match_evidence=evidence,eligibility='Excluded: above experience scope' if years>max_years else 'Experience stretch' if years>=2 else 'Confirm availability from '+p.get('earliest_start','stated graduation'),profile_version=p['version'])
