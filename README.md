### &#x20;**Federal Data Analyst Job Market Analysis**



&#x20; ***Overview***

&#x20; A Python data pipeline that fetches live job postings from the 

&#x20; USAJobs API, parses the response using BeautifulSoup, cleans and 

&#x20; transforms the data with Pandas, and produces insights on skill 

&#x20; demand, salary trends, and remote availability across federal 

&#x20; data analyst roles.



&#x20; ***Tools Used***

\- Python

\- BeautifulSoup4 — HTML parsing

\- Requests — API calls

\- Pandas — data cleaning and transformation

\- Collections (Counter) — skill frequency analysis

\- Logging — pipeline monitoring

\- python-dotenv / config.py — credential management



&#x20;  ***How It Works***

1\. Fetches up to 500 job postings from the USAJobs API

2\. Filters results to genuine Data Analyst titles

3\. Converts API response to HTML and parses with BeautifulSoup

4\. Cleans and transforms data with Pandas

5\. Analyzes skill demand across all postings

6\. Exports cleaned data to CSV for Power BI or Excel dashboards



&#x20; ***Key Findings (May 2026)***

\- Analyzed 72 federal data analyst postings

\- Data and reporting are the most required competencies,

&#x20; appearing in 93% and 72% of postings respectively

\- SQL appears in 12.5% of postings, Python in 6.9% — federal

&#x20; agencies prioritize analytical competency over specific tools

\- Only 4.2% of federal data analyst roles are fully remote

\- Remote roles average $10,247 more annually than on-site

&#x20; — the inverse of private sector norms



&#x20;  ***Setup Instructions***

1\. Clone the repository

2\. Install dependencies: pip install requests beautifulsoup4 

&#x20;  pandas python-dotenv

3\. Register for a free API key at developer.usajobs.gov

4\. Create a .env file in the project folder:

&#x20;  USAJOBS\_API\_KEY = "your-key-here"

&#x20;  USAJOBS\_EMAIL   = "your-email-here"

5\. Run: python "Job Posting Project.py"



&#x20;  ***Output***

\- usajobs\_analysis.csv — cleaned job data with salary columns

\- usajobs\_analysis\_skills.csv — ranked skill frequency table

