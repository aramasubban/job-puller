# Bay Area Mechanical Engineering Job Tracker

Private tracker: https://docs.google.com/spreadsheets/d/1uy2bZwnVGelp7PbFo7xltleZS1Atpqz648Wc67yDrT4/edit

## Refresh policy
Collector: Monday, Wednesday and Friday at 14:23 UTC, before the spreadsheet refresh. Manual workflow dispatch remains available. Code pushes do not launch extra scans.
Spreadsheet: Monday, Wednesday and Friday at 9 a.m. America/Los_Angeles, managed by the existing ChatGPT task. No competing Apps Script clock trigger is needed.

Jobs must score **at least 50/100**. The collector filters fresh jobs and retained failed-source records. `filtered_out_job_ids` identifies previously tracked jobs below the cutoff. Reconciliation removes excluded unsubmitted rows while preserving application history in Applied. Match by Job ID, preserve status, applied date, follow-up, notes and first-seen date, and deduplicate across both tabs. Do not recreate Apply Next.

## Search scope
54 sources, including existing employers plus Bedrock Robotics, Skydio, Figure, Zipline, 1X, Astranis, Saronic, Dexterity, Form Energy, Hadrian, Agility Robotics, Zoox, Lucid Motors, Redwood Materials, Nuro, Waymo, Saildrone and Antora Energy.

Bay Area full-time new-grad / 0–3 year mechanical design, mechanisms, equipment, manufacturing, NPI, automotive/battery, thermal hardware, testing and reliability. Exclude Tesla and building HVAC, software-only roles, senior titles and explicit 4+ year minimums. Pay is a preference, not an exclusion: retain >=50-fit jobs below $140,000 and flag pay. Distinguish published starting pay from a salary ceiling. Include Santa Cruz and Scotts Valley in Bay Area scope. Also include Greater Seattle (Seattle, Bellevue, Redmond, Kirkland, Bothell, Everett, Renton, Kent and nearby hubs). Medical device hardware, surgical robotics and neurotechnology are in scope as of November 4, 2026.

Public company context and career URLs live in the source configuration/feed and are displayed in Coverage. Context explains engineering relevance. Fame, funding and pay add no fit points. Covered companies can have zero qualifying jobs.

## Mechanical fit
The `me-v2` model scores actual duties and required qualifications: discipline (35), mechanical-duty breadth (30), demonstrated tool groups (20), early-career alignment (15). Scores cap at 95, unknown level at 79, two-year requirements at 74, three-year requirements at 64, and ECE-dominant work at 25. Graduation and specialist gaps appear in evidence. Scores prioritize review and are not hiring probabilities.

## Source health
Check generated_at, sources_checked, sources_failed, source_status, minimum_fit_score, filtered_out_job_ids and jobs in data/jobs.json. Failed sources retain eligible previous rows without advancing last_seen. All-source failure retains the previous feed. Missing rows from partial or failed searches are not evidence of closure. Large-employer and HTML coverage is partial. Microsoft is paced; 429 is reported without aggressive retries.

Read live workbook metadata and rows before writes; verify totals, private fields, links, validation, scores and unique IDs afterward. The repository Apps Script source has equivalent safeguards for future installs. Committing it does not deploy the live Google script. The scheduled task reconciles through connected Sheets independently.

## Run locally
```bash
pip install beautifulsoup4
python -m unittest discover -s tests -v
python -m src.puller
```

## Privacy
Only employer-published listing metadata belongs here. Never commit statuses, application notes/dates, resumes, contact information or authorization secrets. Never apply for jobs or contact employers automatically.


## Regional search
Search Bay Area and Greater LA, including LA/Orange County, Ventura and Antelope Valley/Mojave aerospace hubs. Bay Area and LA are live formula views over the Jobs working records; use their Edit status / notes links. Applied and Interviews are combined. Never count regional view rows as additional applications. Keep M/W/F cadence, fit >=50, base-salary upper band >=$140k when disclosed, and existing exclusions. Installing source changes in this repository does not deploy Apps Script.

## Coverage and screening audit
The source registry now includes ALSO (Ridealso), Freeform and Weave Robotics. Routine refreshes still run only M/W/F. Official posting titles and requirements are authoritative; LinkedIn/aggregators are discovery leads and can retain old staff titles or repost dates.

Structured ATS scans retain public exclusion reasons in `excluded_roles`, plus `raw_postings` and `excluded_relevant` in source status. Zero eligible matches must not be presented as zero open jobs. For example, Bedrock's Mechanical Systems Integration Engineer is checked but excluded for its explicit 5+ years requirement. ALSO's Mechanical Hardware Test & Validation Engineer (All Levels) accepts academic/personal/internship testing projects and is eligible.

The scheduled sheet task must compare a bounded discovery search against the registry before each existing refresh, validate new employer career sites, and enroll verified sources. It must also display useful exclusion evidence in existing Coverage/Overview, without extra tabs or extra collection cadence. Failed-source roles keep their prior evidence-backed scores when no fresh description is available.


## Search-quality correction (October 19)
Amazon, KLA, Joby Aviation and Applied Materials now have registered employer adapters. Amazon uses official search JSON with all listed locations; Joby uses paginated iCIMS plus independently discovered posting URLs; KLA and Applied Materials use Workday with configurable pagination, targeted queries and pinned known posting paths. Workday, iCIMS and search-limited sources are partial and their absence cannot establish closure. NPI equipment/motion-control work is scored as mechanical systems; mixed alternative-domain recruitment must not be treated as mandatory expertise in every electrical discipline. Degree-specific required experience is evaluated against the bachelor route. ECE-only roles remain below 50. Explicitly report registry coverage, candidate totals, exclusions and source failures separately. K2 Development Test Engineer 5038677008 was already present at 71.


## Evidence ranking (optional private candidate profile)

Set `JOB_CANDIDATE_PROFILE` to a JSON file with evidence-backed domains, duty
patterns and supported/undemonstrated tools. With no profile the existing generic
ME heuristic remains available. The tracker automation MUST supply its private
profile and assert `match_version == evidence-v1` before publishing scores.
Profile files, personalized feeds/reasons and application data must not be
committed. Public JD descriptions are retained in output for reproducible
rescoring; missing descriptions never qualify from a title alone.

Personal ranking uses domain relevance /25, transferable responsibilities /35,
tool coverage /20, and experience alignment /20. Caps enforce missing evidence,
wrong discipline, required graduate degrees and incompatible start windows.
Scores are heuristic priority values, not hiring probabilities. Full-time years
are not inferred from overlapping student projects. Required and preferred
qualifications remain distinct. Salary and employer prestige earn no points.
The evidence field supplies the particular prior work behind each score and
shows the component breakdown and eligibility checks. A score change does not
make a job new or reset its first-seen date.

Tesla uses its public inventory plus full job-detail API, bounded to 150
relevant details and honestly marked partial; detail failures cannot imply
closure. Search-index-only roles are leads, never verified open jobs.

## Expanded search mode

The collector supports an optional broader physical-engineering search across all
California, Greater Seattle and New York City. Select it with
`JOB_SEARCH_SCOPE=ca-seattle-nyc` and set `JOB_MAX_REQUIRED_YEARS=5` to retain
four-to-five-year individual-contributor stretches. Without these settings the
legacy geography and three-year limit remain available.

A private evidence profile can set `max_required_years`, `earliest_start`,
`general_engineering_years` and `active_clearance`. Experience stretches receive
explicit gaps and bounded scores; preferred qualifications stay distinct from
minimum requirements. Never infer specialist tenure or clearance credentials.
Public HTML sources may specify verified `job_urls` for full-description checks
when the career index cannot expose links. These remain bounded partial scans.
