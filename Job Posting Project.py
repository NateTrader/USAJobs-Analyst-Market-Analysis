# -*- coding: utf-8 -*-
"""
Created on Fri Apr 17 08:22:24 2026

@author: Kreationze
"""
import os
import re
import json
import logging
from collections import Counter

import requests
from bs4 import BeautifulSoup
import pandas as pd
from dotenv import load_dotenv


logging.basicConfig(level=logging.INFO, 
                    format="%(asctime)s — %(levelname)s — %(message)s")

log = logging.getLogger(__name__)


load_dotenv()

API_KEY = os.getenv("USAJOBS_API_KEY")

EMAIL = os.getenv("USAJOBS_EMAIL")
BASE_URL  = "https://data.usajobs.gov/api/search"

KEYWORD          = "data analyst"
RESULTS_PER_PAGE = 500
OUTPUT_FILE      = "usajobs_analysis.csv"

SKILLS_TO_TRACK = [
    "sql", "structured query language", "python", "excel", "microsoft excel", 
    "power bi", "powerbi", "pandas", "r programming", "beautifulsoup",
    "google analytics",
    
    "data analysis", "data management", "statistical analysis", "data visualization",
    "database", "reporting", "analytical", "quantitative", "qualitative",
    "business intelligence", "data collection", "data mining", "predictive analytics",
    "performance metrics", "kpi", "microsoft office", "spreadsheet", "data systems",
    "analysis", "statistical", "information management", "metrics", "quality assurance",
    "data", "data operations", "data strategies", "data analytics", "data officer",
    "data analyst", "reporting", "compliance", "audit", "monitoring", "research"
]


def scrape_jobs(keyword: str, results_per_page: int) -> list:
    """
    Sends an authenticated GET request to the USAJobs API.
    Returns a list of raw job result dictionaries.
    """
    
    if not API_KEY or not EMAIL:
        log.error("Missing API credentials. Check your .env file.")
        return []
    
    headers = {
            "Host": "data.usajobs.gov",
            "User-Agent": EMAIL,
            "Authorization-Key": API_KEY
    }
    
    params = {"Keyword": keyword,
              "Resultsperpage": results_per_page,
    }
    
    try:
        response = requests.get(BASE_URL, headers=headers, params=params, timeout=10)
        response.raise_for_status()
        
    except requests.exceptions.HTTPError as e:
        log.error(f"HTTP Error, {e}")
        return []
    except requests.exceptions.ConnectionError():
        log.error("Connection Failed. Check your internet connection.")
        return []
    except requests.exceptions.Timeout():
        log.error("Request timed out after 10 seconds")
        return []
    
    data = response.json()
    
    
    job_results = data.get("SearchResult", {}).get("SearchResultItems", [])
    
    
    analyst_titles = ["data analyst", "data systems", "data analytics", 
                      "business intelligence", "information analyst", 
                      "data operations", "data management", "analytics", 
                      "business analyst", "reporting analyst", 
                      "intelligence analyst", "program analyst"]
    
    filtered_results = [
        item for item in job_results
        if any(
                title in item.get("MatchedObjectDescriptor", {})
                    .get("PositionTitle", "")
                    .lower()
                for title in analyst_titles
        )
    ]
    
    log.info(f"Retrieved {len(job_results)} listings from USAJobs API.")
    log.info(f"Filtered to {len(filtered_results)} analyst-releveant listings.")
    return filtered_results
    
    
def build_html(job_results: list) -> str:
    """
    Converts raw API response dictionaries into an HTML string.
    """
    
    html_parts = ["<html><body><div class='job-listings'>"]    
    
    for item in job_results:
        job = item.get("MatchedObjectDescriptor", {})
        title = job.get("PositionTitle", "Unknown")
        company = job.get("JobTitle", "Unknown")
        location = job.get("PositionLocationDisplay", "Remote")
        
        remuneration = job.get("PositionRemuneration", [])
        
        if remuneration:
            sal_min = int(float(remuneration[0].get("MinimumRange", 0)))
            sal_max = int(float(remuneration[0].get("MaximumRange", 0)))
            salary = f"${sal_min:,} - ${sal_max:,}"
        else:
            salary = "Not disclosed"
        
        qualifications = (
            job.get("UserArea", {})
               .get("Details", {})
               .get("MajorDuties", "")
        )
        
        requirements = (
            job.get("UserArea", {})
               .get("Details", {})
               .get("Requirements", "")
        )
        
        summary = (
            job.get("UserArea", {})
               .get("Details", {})
               .get("JobSummary", "")
        )
        
        description = f"{summary} {qualifications} {requirements}".strip()
        if not description:
            description = "No description available"
    
        html_parts.append(f"""
        <div class="job-card">
            <h2 class="job-title">{title}</h2>
            <p class="company">{company}</p>
            <p class="location">{location}</p>
            <p class="salary">{salary}</p>
            <p class="description">{description}</p>
        </div>
        """)
        
    html_parts.append("</div></body></html>")
    return "".join(html_parts)


def parse_html(html_content: str) -> list:
    """
    Parses the HTML string with BeautifulSoup and extracts
    structured data from each job card. Returns a list of
    clean dictionaries ready for Pandas.
    """
    
    soup = BeautifulSoup(html_content, "html.parser")
    
    job_cards = soup.find_all("div", class_ ="job-card")
    
    parsed_jobs = []
    
    for card in job_cards:
        parsed_jobs.append({
            "title":        card.find("h2", class_="job-title").get_text(strip=True),
            "company":      card.find("p", class_="company").get_text(strip=True),
            "location":     card.find("p", class_="location").get_text(strip=True),
            "salary_raw":   card.find("p", class_="salary").get_text(strip=True),
            "description":  card.find("p", class_="description").get_text(strip=True),
            })


    log.info(f"BeautifulSoup parsed {len(parsed_jobs)} job cards")
    return parsed_jobs


def clean_data(jobs: list) -> pd.DataFrame:
    """
    Loads raw job dictionaries into a Pandas DataFrame,
    standardizes location types, and parses salary strings
    into numeric columns for analysis.
    """
    
    df = pd.DataFrame(jobs)
    
    def classify_location(loc: str) -> str:
        loc = loc.lower()
        if "anywhere" in loc or ("remote" in loc and "hybrid" not in loc):
            return "Remote"
        elif "hybrid" in loc:
            return "Hybrid"
        return "On-site"
    
    df["work_type"] = df["location"].apply(classify_location)
    
    def parse_salary(salary_str: str) -> pd.Series:
        numbers = re.findall(r"\$[\d,]+", salary_str)
        
        if len(numbers) == 2:
            low  = int(numbers[0].replace("$", "").replace(",", ""))
            high = int(numbers[1].replace("$", "").replace(",", ""))
            return pd.Series([low, high, round((low + high) / 2)])
        return pd.Series([None, None, None])
    
    df[["salary_low", "salary_high", "salary_avg"]] = df["salary_raw"].apply(parse_salary)
    
    df = df.dropna(subset=["salary_low"])
    
    log.info(f"Clean dataset: {len(df)} postings with salary data")
    return df

def analyze_skills(df: pd.DataFrame) -> pd.DataFrame:
    """
    Scans job descriptions for tracked skill keywords.
    Returns a ranked DataFrame of skill frequency.
    """
    
    skill_counts = Counter()
    
    for description in df["description"].str.lower():
        for skill in SKILLS_TO_TRACK:
            if skill in description:
                skill_counts[skill] += 1
    
    skill_df = pd.DataFrame(
        skill_counts.most_common(),
        columns=["Skill", "Job Postings"]
        )
    
    skill_df["% of Postings"] = (
        (skill_df["Job Postings"] / len(df) * 100)
        .round(1)
        .astype(str) + "%"
        )
    
    log.info(f"Skill analysis complete. Tracked {len(skill_counts)} skills across {len(df)} postings.")
    
    return skill_df


def generate_insights(df: pd.DataFrame, skill_df: pd.DataFrame) -> None:
    """
    Prints a formatted summary report of key findings.
    """
    
    print("\n" + "=" * 60)
    print("  USAJOBS DATA ANALYST MARKET — ANALYSIS SUMMARY")
    print("=" * 60)
    
    work_counts = df["work_type"].value_counts()
    
    print("\n WORK ARRANGEMENT:")
    for work_type, count in work_counts.items():
        pct = round(count / len(df) * 100, 1)
        print(f"{work_type:<12} {count} postings ({pct}%)")
    
    print("\n SALARY INSIGHTS:")
    print(f"   Average Low:      ${df['salary_low'].mean():>10,.0f}")
    print(f"   Average High:     ${df['salary_high'].mean():>10,.0f}")
    print(f"   Average Midpoint: ${df['salary_avg'].mean():>10,.0f}")
    
    remote_df = df[df["work_type"] == "Remote"]
    onsite_df = df[df["work_type"] == "On-site"]
    
    if not remote_df.empty and not onsite_df.empty:
        remote_avg = remote_df["salary_avg"].mean()
        onsite_avg = onsite_df["salary_avg"].mean()
        premium    = onsite_avg - remote_avg
        print(f"\n  Remote Average: ${remote_avg:>10,.0f}")
        print(f"   On-site Average: ${onsite_avg:>10,.0f}")
        if premium >= 0:
            print(f"   On-site Premium: ${premium:>10,.0f} more per year")
        else:
            print(f"   Remote  Premium: ${abs(premium):>10,.0f} more per year")
    
    print("\n TOP SKILLS BY FREQUENCY:")
    print(skill_df.to_string(index=False))
    
    top_skill = skill_df.iloc[0]["Skill"].upper() if len(skill_df) > 0 else "N/A"
    second_skill = skill_df.iloc[1]["Skill"].upper() if len(skill_df) > 1 else "N/A"
    
    remote_pct = round(
        work_counts.get("Remote", 0) / len(df) * 100, 1
        )
    
    print(f"""
    KEY FINDINGS:
    1. {top_skill} and {second_skill} are the most in-demand skills.
    2. {remote_pct}% of analyzed postings are fully remote.
    3. Federal data analyst roles average ${df['salary_avg'].mean():,.0f} annually
    4. Government postings emphasize analytical competencies over specific tools
     """)
    print("=" * 60 + "\n")
    

def export_results(df: pd.DataFrame, skill_df: pd.DataFrame) -> None:
    """
    Exports the cleaned job data and skill analysis to CSV files
    for use in Excel or Power BI dashboards.
    """
    
    jobs_file = OUTPUT_FILE
    skills_file = OUTPUT_FILE.replace(".csv", "_skills.csv")
    
    df.to_csv(jobs_file, index=False)
    skill_df.to_csv(skills_file, index=False)
    
    log.info(f"Exported job data to {jobs_file}")
    log.info(f"Exported skill data to {skills_file}")
    log.info("Import either file into Power BI or Excel to build dashboards.")
    
    
def main() -> None:
    """
    Orchestrates the full pipeline in sequential steps.
    """
    
    log.info("Step 1: Fetching jobs from USA JOBS API")
    raw_results = scrape_jobs(KEYWORD, RESULTS_PER_PAGE)
    if not raw_results:
        log.error("No results returned. Exiting.")
        return
    
    log.info("Step 2: Building HTML from API Response")
    html_content = build_html(raw_results)
    
    log.info("Step 3: Parsing HTML with BeautifulSoup")
    parsed_jobs = parse_html(html_content)
    if not parsed_jobs:
        log.error("Parsing returned no jobs. Exiting")
        return
    
    log.info("Step 4: Cleaning and transforming data")
    df = clean_data(parsed_jobs)
    
    log.info("Step 5: Analyzing skill demand")
    skill_df = analyze_skills(df)
    
    log.info("Step 6: Generating insights")
    generate_insights(df, skill_df)
    
    log.info("Step 7: Exporting results")
    export_results(df, skill_df)
    

if __name__ == "__main__":
    main()
   
    
    
    


    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    

