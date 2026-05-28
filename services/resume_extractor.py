"""
Resume Extractor Service
Core NLP engine using regex and heuristics to extract structured information
from resume text.
"""

import re
import os
import json
import logging
from typing import Dict, List, Optional, Any

from services.skill_matcher import load_skills_db, match_skills, categorize_skills

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# Common section header keywords (used to exclude them from name detection)
SECTION_HEADERS = {
    'summary', 'objective', 'profile', 'about', 'experience', 'education',
    'skills', 'projects', 'certifications', 'awards', 'publications',
    'references', 'interests', 'hobbies', 'activities', 'volunteer',
    'languages', 'courses', 'training', 'achievements', 'work history',
    'employment', 'professional', 'technical', 'academic', 'qualification',
    'qualifications', 'contact', 'personal', 'career', 'highlights',
    'competencies', 'expertise', 'strengths', 'accomplishments',
    'work experience', 'professional experience', 'relevant experience',
    'additional information', 'extracurricular', 'leadership',
    'research', 'patents', 'memberships', 'affiliations',
}

# US states (full names and abbreviations)
US_STATES = {
    'Alabama', 'Alaska', 'Arizona', 'Arkansas', 'California', 'Colorado',
    'Connecticut', 'Delaware', 'Florida', 'Georgia', 'Hawaii', 'Idaho',
    'Illinois', 'Indiana', 'Iowa', 'Kansas', 'Kentucky', 'Louisiana',
    'Maine', 'Maryland', 'Massachusetts', 'Michigan', 'Minnesota',
    'Mississippi', 'Missouri', 'Montana', 'Nebraska', 'Nevada',
    'New Hampshire', 'New Jersey', 'New Mexico', 'New York',
    'North Carolina', 'North Dakota', 'Ohio', 'Oklahoma', 'Oregon',
    'Pennsylvania', 'Rhode Island', 'South Carolina', 'South Dakota',
    'Tennessee', 'Texas', 'Utah', 'Vermont', 'Virginia', 'Washington',
    'West Virginia', 'Wisconsin', 'Wyoming',
    'AL', 'AK', 'AZ', 'AR', 'CA', 'CO', 'CT', 'DE', 'FL', 'GA',
    'HI', 'ID', 'IL', 'IN', 'IA', 'KS', 'KY', 'LA', 'ME', 'MD',
    'MA', 'MI', 'MN', 'MS', 'MO', 'MT', 'NE', 'NV', 'NH', 'NJ',
    'NM', 'NY', 'NC', 'ND', 'OH', 'OK', 'OR', 'PA', 'RI', 'SC',
    'SD', 'TN', 'TX', 'UT', 'VT', 'VA', 'WA', 'WV', 'WI', 'WY',
    'DC',
}

# Major cities for location detection
MAJOR_CITIES = {
    'New York', 'Los Angeles', 'Chicago', 'Houston', 'Phoenix', 'Philadelphia',
    'San Antonio', 'San Diego', 'Dallas', 'San Jose', 'Austin', 'Jacksonville',
    'Fort Worth', 'Columbus', 'Charlotte', 'Indianapolis', 'San Francisco',
    'Seattle', 'Denver', 'Nashville', 'Oklahoma City', 'El Paso', 'Washington',
    'Boston', 'Las Vegas', 'Portland', 'Memphis', 'Louisville', 'Baltimore',
    'Milwaukee', 'Albuquerque', 'Tucson', 'Fresno', 'Sacramento', 'Mesa',
    'Kansas City', 'Atlanta', 'Omaha', 'Colorado Springs', 'Raleigh',
    'Long Beach', 'Virginia Beach', 'Miami', 'Oakland', 'Minneapolis',
    'Tampa', 'Tulsa', 'Arlington', 'New Orleans', 'Wichita', 'Cleveland',
    'Bakersfield', 'Aurora', 'Anaheim', 'Honolulu', 'Santa Ana', 'Riverside',
    'Corpus Christi', 'Lexington', 'Pittsburgh', 'Anchorage', 'Stockton',
    'Cincinnati', 'Saint Paul', 'Greensboro', 'Toledo', 'Newark', 'Plano',
    'Henderson', 'Lincoln', 'Orlando', 'Jersey City', 'Chandler', 'St. Louis',
    'Buffalo', 'Madison', 'Lubbock', 'Scottsdale', 'Reno', 'Glendale',
    'Gilbert', 'Winston-Salem', 'North Las Vegas', 'Norfolk', 'Chesapeake',
    'Irving', 'Hialeah', 'Garland', 'Fremont', 'Richmond', 'Boise',
    'Baton Rouge', 'Des Moines', 'Spokane', 'Birmingham', 'Rochester',
    'Modesto', 'Tacoma', 'Fontana', 'Moreno Valley', 'Fayetteville',
    'Bangalore', 'Mumbai', 'Delhi', 'Hyderabad', 'Chennai', 'Pune', 'Kolkata',
    'London', 'Berlin', 'Paris', 'Tokyo', 'Singapore', 'Sydney', 'Melbourne',
    'Toronto', 'Vancouver', 'Montreal', 'Dubai', 'Shanghai', 'Beijing',
    'Shenzhen', 'Seoul', 'Hong Kong', 'Taipei', 'Bangkok', 'Jakarta',
    'Kuala Lumpur', 'Manila', 'Hanoi', 'Ho Chi Minh City',
}

# Countries for location detection
COUNTRIES = {
    'United States', 'USA', 'US', 'India', 'United Kingdom', 'UK', 'Canada',
    'Australia', 'Germany', 'France', 'Japan', 'China', 'Singapore',
    'Netherlands', 'Sweden', 'Switzerland', 'Ireland', 'Israel', 'Brazil',
    'South Korea', 'UAE', 'New Zealand', 'Spain', 'Italy', 'Mexico',
    'Indonesia', 'Thailand', 'Vietnam', 'Philippines', 'Malaysia', 'Taiwan',
    'Poland', 'Czech Republic', 'Romania', 'Portugal', 'Denmark', 'Finland',
    'Norway', 'Belgium', 'Austria', 'Argentina', 'Chile', 'Colombia',
    'South Africa', 'Nigeria', 'Kenya', 'Egypt', 'Turkey', 'Russia',
    'Ukraine', 'Pakistan', 'Bangladesh', 'Sri Lanka', 'Nepal',
}

# Degree patterns
DEGREE_PATTERNS = [
    r"(?:Doctor\s+of\s+Philosophy|Ph\.?D\.?|D\.Phil\.?)",
    r"(?:Master\s+of\s+Business\s+Administration|M\.?B\.?A\.?)",
    r"(?:Master\s+of\s+Science|M\.?S\.?c?\.?|M\.?Tech\.?|M\.?Eng\.?|M\.?A\.?|Master(?:'s)?)",
    r"(?:Bachelor\s+of\s+(?:Science|Technology|Arts|Engineering|Commerce)|B\.?S\.?c?\.?|B\.?Tech\.?|B\.?Eng\.?|B\.?A\.?|B\.?Com\.?|B\.?E\.?|Bachelor(?:'s)?)",
    r"(?:Associate(?:'s)?\s+(?:of\s+(?:Science|Arts))?|A\.?S\.?|A\.?A\.?)",
    r"(?:Diploma|Certificate|Certification)",
    r"(?:Doctor\s+of\s+Medicine|M\.?D\.?)",
    r"(?:Juris\s+Doctor|J\.?D\.?)",
    r"(?:Doctor\s+of\s+Education|Ed\.?D\.?)",
]

# Job title patterns (common titles for experience extraction)
COMMON_JOB_TITLES = [
    r"(?:Senior|Junior|Lead|Principal|Staff|Chief|Head|Director|VP|Vice\s+President)",
    r"(?:Software|Frontend|Backend|Full[\s-]?Stack|DevOps|Cloud|Data|ML|AI|QA|Test|Mobile|Web|Platform|Infrastructure|Security|Network|Systems?|Database|Site\s+Reliability)",
    r"(?:Engineer|Developer|Architect|Manager|Analyst|Scientist|Designer|Administrator|Consultant|Specialist|Coordinator|Associate|Intern|Trainee|Fellow|Researcher|Lead|Officer|Strategist|Evangelist)",
]

# Month names for date parsing
MONTHS = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"


# ---------------------------------------------------------------------------
# Extraction Functions
# ---------------------------------------------------------------------------

def extract_name(text: str) -> Optional[str]:
    """
    Extract the candidate's name from the resume text.

    Heuristic: Look at the first 3-5 non-empty lines for a line that contains
    2-4 capitalized words and does not contain common section headers, email
    addresses, phone numbers, or URLs.

    Args:
        text: The full resume text.

    Returns:
        The extracted name string, or None if no name could be identified.
    """
    if not text:
        return None

    lines = text.strip().split('\n')

    # Take the first 5 non-empty lines
    candidate_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped:
            candidate_lines.append(stripped)
            if len(candidate_lines) >= 5:
                break

    # Patterns to exclude
    email_pattern = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
    phone_pattern = re.compile(r'[\+]?\d[\d\s\-\(\)\.]{7,}')
    url_pattern = re.compile(r'(?:https?://|www\.)\S+', re.IGNORECASE)
    linkedin_pattern = re.compile(r'linkedin\.com', re.IGNORECASE)
    github_pattern = re.compile(r'github\.com', re.IGNORECASE)

    for line in candidate_lines:
        # Skip lines with emails, phones, URLs
        if email_pattern.search(line):
            continue
        if phone_pattern.search(line):
            continue
        if url_pattern.search(line):
            continue
        if linkedin_pattern.search(line):
            continue
        if github_pattern.search(line):
            continue

        # Skip lines that match common section headers
        line_lower = line.lower().strip().rstrip(':')
        if line_lower in SECTION_HEADERS:
            continue

        # Check if the line looks like a name: 2-4 capitalized words
        # Allow for initials (single uppercase letter followed by a period)
        # Names can contain hyphens, apostrophes
        name_pattern = re.compile(
            r"^[A-Z][a-zA-Z'\-\.]*"               # First word starts uppercase
            r"(?:\s+[A-Z][a-zA-Z'\-\.]*){1,3}$"    # 1-3 more capitalized words
        )

        cleaned_line = line.strip()
        if name_pattern.match(cleaned_line):
            # Additional check: should not contain digits
            if re.search(r'\d', cleaned_line):
                continue
            # Should not be too long (likely a sentence, not a name)
            if len(cleaned_line) > 50:
                continue
            # Should not contain common non-name words
            non_name_words = {'resume', 'curriculum', 'vitae', 'cv', 'page', 'date'}
            if any(word.lower() in non_name_words for word in cleaned_line.split()):
                continue

            logger.info(f"Extracted name: '{cleaned_line}'")
            return cleaned_line

    # Fallback: try a less strict pattern — first non-empty line that has
    # at least 2 words and starts with uppercase
    for line in candidate_lines[:3]:
        stripped = line.strip()
        words = stripped.split()
        if (
            len(words) >= 2
            and len(words) <= 4
            and words[0][0].isupper()
            and not email_pattern.search(stripped)
            and not phone_pattern.search(stripped)
            and not url_pattern.search(stripped)
            and not any(char.isdigit() for char in stripped)
            and stripped.lower().rstrip(':') not in SECTION_HEADERS
        ):
            logger.info(f"Extracted name (fallback): '{stripped}'")
            return stripped

    logger.warning("Could not extract name from resume.")
    return None


def extract_email(text: str) -> Optional[str]:
    """
    Extract the first email address found in the resume text.

    Args:
        text: The full resume text.

    Returns:
        The extracted email address string, or None if not found.
    """
    if not text:
        return None

    pattern = re.compile(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}')
    match = pattern.search(text)
    if match:
        email = match.group(0)
        logger.info(f"Extracted email: '{email}'")
        return email

    logger.warning("No email address found in resume.")
    return None


def extract_phone(text: str) -> Optional[str]:
    """
    Extract the first phone number found in the resume text.

    Supports multiple formats:
        - +1 (123) 456-7890
        - 123-456-7890
        - (123)456-7890
        - (123) 456-7890
        - 123.456.7890
        - 1234567890
        - +91-XXXXX-XXXXX
        - +91 XXXXX XXXXX
        - +1-123-456-7890
        - +44 20 7123 4567

    Args:
        text: The full resume text.

    Returns:
        The extracted phone number string, or None if not found.
    """
    if not text:
        return None

    # Comprehensive phone number regex
    phone_patterns = [
        # International format: +XX (XXX) XXX-XXXX or +XX-XXXXX-XXXXX
        r'\+?\d{1,3}[\s\-]?\(?\d{2,5}\)?[\s\-]?\d{3,5}[\s\-]?\d{3,5}',
        # US format: (123) 456-7890 or (123)456-7890
        r'\(?\d{3}\)?[\s\.\-]?\d{3}[\s\.\-]?\d{4}',
        # Indian format: +91-XXXXX-XXXXX or +91 XXXXX XXXXX
        r'\+?91[\s\-]?\d{5}[\s\-]?\d{5}',
        # Simple format: 10+ digits
        r'\+?\d[\d\s\-\.]{8,15}\d',
    ]

    combined_pattern = '|'.join(f'({p})' for p in phone_patterns)
    match = re.search(combined_pattern, text)
    if match:
        phone = match.group(0).strip()
        # Clean up: remove extra whitespace
        phone = re.sub(r'\s+', ' ', phone).strip()
        logger.info(f"Extracted phone: '{phone}'")
        return phone

    logger.warning("No phone number found in resume.")
    return None


def extract_linkedin(text: str) -> Optional[str]:
    """
    Extract a LinkedIn profile URL from the resume text.

    Args:
        text: The full resume text.

    Returns:
        The extracted LinkedIn URL string, or None if not found.
    """
    if not text:
        return None

    pattern = re.compile(
        r'(?:https?://)?(?:www\.)?linkedin\.com/in/[\w\-]+/?',
        re.IGNORECASE
    )
    match = pattern.search(text)
    if match:
        linkedin_url = match.group(0).strip().rstrip('/')
        # Ensure it starts with https://
        if not linkedin_url.startswith('http'):
            linkedin_url = 'https://' + linkedin_url
        logger.info(f"Extracted LinkedIn: '{linkedin_url}'")
        return linkedin_url

    logger.warning("No LinkedIn URL found in resume.")
    return None


def extract_github(text: str) -> Optional[str]:
    """
    Extract a GitHub profile URL from the resume text.

    Args:
        text: The full resume text.

    Returns:
        The extracted GitHub URL string, or None if not found.
    """
    if not text:
        return None

    pattern = re.compile(
        r'(?:https?://)?(?:www\.)?github\.com/[\w\-]+/?',
        re.IGNORECASE
    )
    match = pattern.search(text)
    if match:
        github_url = match.group(0).strip().rstrip('/')
        # Ensure it starts with https://
        if not github_url.startswith('http'):
            github_url = 'https://' + github_url
        logger.info(f"Extracted GitHub: '{github_url}'")
        return github_url

    logger.warning("No GitHub URL found in resume.")
    return None


def extract_location(text: str) -> Optional[str]:
    """
    Extract location from the resume text by looking for 'City, State',
    'City, Country' patterns in the first 5 non-empty lines.

    Args:
        text: The full resume text.

    Returns:
        The extracted location string, or None if not found.
    """
    if not text:
        return None

    lines = text.strip().split('\n')
    candidate_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped:
            candidate_lines.append(stripped)
            if len(candidate_lines) >= 5:
                break

    full_search_text = '\n'.join(candidate_lines)

    # Pattern 1: Explicit "City, State" or "City, State ZIP" patterns
    # Matches things like "San Francisco, CA", "New York, NY 10001"
    for state in US_STATES:
        escaped_state = re.escape(state)
        pattern = re.compile(
            rf'([A-Z][a-zA-Z\s\.\-]+),\s*{escaped_state}(?:\s+\d{{5}}(?:-\d{{4}})?)?',
            re.IGNORECASE
        )
        match = pattern.search(full_search_text)
        if match:
            location = match.group(0).strip()
            logger.info(f"Extracted location (City, State): '{location}'")
            return location

    # Pattern 2: Known city names in the first few lines
    for city in sorted(MAJOR_CITIES, key=len, reverse=True):
        escaped_city = re.escape(city)
        # Look for "City, Something" pattern
        pattern = re.compile(
            rf'\b{escaped_city}\b\s*,\s*[\w\s]+',
            re.IGNORECASE
        )
        match = pattern.search(full_search_text)
        if match:
            # Grab the match but limit to reasonable length
            location = match.group(0).strip()
            # Trim to just "City, State/Country" — at most ~40 chars
            if len(location) > 40:
                location = location[:40].rsplit(',', 1)[0] + ',' + location[:40].rsplit(',', 1)[-1] if ',' in location[:40] else location[:40]
            logger.info(f"Extracted location (known city): '{location}'")
            return location

    # Pattern 3: Look for country names
    for country in sorted(COUNTRIES, key=len, reverse=True):
        if len(country) <= 2:
            continue  # Skip short abbreviations to avoid false positives
        escaped_country = re.escape(country)
        pattern = re.compile(rf'\b{escaped_country}\b', re.IGNORECASE)
        match = pattern.search(full_search_text)
        if match:
            # Try to find preceding city
            before_match = full_search_text[:match.start()]
            city_comma_pattern = re.compile(r'([A-Z][a-zA-Z\s\.\-]+),\s*$')
            city_match = city_comma_pattern.search(before_match)
            if city_match:
                location = f"{city_match.group(1).strip()}, {country}"
            else:
                location = country
            logger.info(f"Extracted location (country): '{location}'")
            return location

    # Pattern 4: Generic "City, State/Country" pattern in the header area
    generic_location = re.compile(
        r'([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)?)\s*,\s*([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)?)'
    )
    for line in candidate_lines:
        match = generic_location.search(line)
        if match:
            potential_location = match.group(0).strip()
            # Validate it's not a name or section header
            first_part = match.group(1).strip().lower()
            second_part = match.group(2).strip().lower()
            if first_part not in SECTION_HEADERS and second_part not in SECTION_HEADERS:
                logger.info(f"Extracted location (generic): '{potential_location}'")
                return potential_location

    logger.warning("No location found in resume.")
    return None


def extract_skills(text: str, skills_db: Dict[str, List[str]]) -> List[Dict[str, str]]:
    """
    Extract skills from resume text by matching against the skills database.

    Args:
        text: The full resume text.
        skills_db: Dictionary mapping category names to lists of skill names.

    Returns:
        List of dicts with {'name': str, 'category': str} for each matched skill.
    """
    if not text or not skills_db:
        return []

    matched = match_skills(text, skills_db)
    categorized = categorize_skills(matched, skills_db)

    result = []
    for category, skill_list in categorized.items():
        for skill_name in skill_list:
            result.append({
                'name': skill_name,
                'category': category,
            })

    logger.info(f"Extracted {len(result)} skills.")
    return result


def extract_education(text: str) -> List[Dict[str, Any]]:
    """
    Extract education entries from the resume text.

    Looks for an education section and extracts degree, institution, year, and
    GPA information.

    Args:
        text: The full resume text.

    Returns:
        List of dicts with keys: 'degree', 'institution', 'year', 'gpa'.
    """
    if not text:
        return []

    # Find education section
    education_section = _extract_section(
        text,
        headers=[
            'education', 'academic', 'qualification', 'qualifications',
            'academic background', 'educational background',
            'academic qualifications', 'academic history',
        ]
    )

    if not education_section:
        logger.warning("No education section found.")
        return []

    entries = []

    # Build combined degree pattern
    degree_combined = '|'.join(DEGREE_PATTERNS)
    degree_regex = re.compile(degree_combined, re.IGNORECASE)

    # Split education section into chunks (by double newline or by degree match)
    # We'll process line by line and group around degree matches
    lines = education_section.strip().split('\n')

    current_entry = {}
    for line in lines:
        stripped = line.strip()
        if not stripped:
            # Empty line might indicate a new entry
            if current_entry:
                entries.append(current_entry)
                current_entry = {}
            continue

        # Check for degree
        degree_match = degree_regex.search(stripped)
        if degree_match:
            # If we already have a partial entry, save it and start a new one
            if current_entry and 'degree' in current_entry:
                entries.append(current_entry)
                current_entry = {}

            # Extract the full degree text (may include field of study)
            degree_text = stripped
            # Try to get a cleaner version: degree + field
            degree_with_field = re.search(
                rf'({degree_combined})\s*(?:in\s+|of\s+|[-–—,]\s*)?([A-Za-z\s&/]+)?',
                stripped,
                re.IGNORECASE
            )
            if degree_with_field:
                degree_name = degree_with_field.group(1).strip()
                field = degree_with_field.group(2)
                if field:
                    field = field.strip().rstrip(',').strip()
                    if field and len(field) > 2:
                        degree_name = f"{degree_name} in {field}"
                current_entry['degree'] = degree_name
            else:
                current_entry['degree'] = degree_match.group(0).strip()

        # Check for year (4-digit number between 1950 and 2035)
        year_matches = re.findall(r'\b((?:19|20)\d{2})\b', stripped)
        if year_matches:
            if len(year_matches) >= 2:
                current_entry['year'] = f"{year_matches[0]} - {year_matches[-1]}"
            else:
                current_entry['year'] = year_matches[0]

        # Check for GPA
        gpa_match = re.search(
            r'(?:GPA|CGPA|Grade|Score|Percentage)[\s:]*(\d+\.?\d*)\s*(?:/\s*(\d+\.?\d*))?',
            stripped,
            re.IGNORECASE
        )
        if gpa_match:
            gpa_val = gpa_match.group(1)
            gpa_scale = gpa_match.group(2)
            if gpa_scale:
                current_entry['gpa'] = f"{gpa_val}/{gpa_scale}"
            else:
                current_entry['gpa'] = gpa_val

        # Check for institution name (a line with capitalized words that is
        # not a degree, not a date, and not a GPA)
        if (
            not degree_match
            and not gpa_match
            and not re.match(r'^\d{4}', stripped)
            and 'institution' not in current_entry
        ):
            # Check if it looks like an institution name
            # Heuristic: contains words like University, College, Institute, School
            institution_keywords = [
                'university', 'college', 'institute', 'school', 'academy',
                'polytechnic', 'iit', 'nit', 'iiit', 'bits', 'mit', 'stanford',
                'harvard', 'oxford', 'cambridge',
            ]
            if any(kw in stripped.lower() for kw in institution_keywords):
                current_entry['institution'] = stripped
            elif (
                re.match(r'^[A-Z]', stripped)
                and len(stripped.split()) >= 2
                and not re.search(r'@|http|www\.|\.com|\.org', stripped, re.IGNORECASE)
                and 'degree' in current_entry
                and 'institution' not in current_entry
            ):
                # Probably an institution name if we already have a degree
                current_entry['institution'] = stripped

    # Don't forget the last entry
    if current_entry:
        entries.append(current_entry)

    # Filter out entries without at least a degree or institution
    entries = [e for e in entries if e.get('degree') or e.get('institution')]

    # Ensure all entries have all keys
    for entry in entries:
        entry.setdefault('degree', None)
        entry.setdefault('institution', None)
        entry.setdefault('year', None)
        entry.setdefault('gpa', None)

    logger.info(f"Extracted {len(entries)} education entries.")
    return entries


def extract_experience(text: str) -> List[Dict[str, Any]]:
    """
    Extract work experience entries from the resume text.

    Looks for an experience section and extracts company, title, dates, and
    description.

    Args:
        text: The full resume text.

    Returns:
        List of dicts with keys: 'company', 'title', 'dates', 'description'.
    """
    if not text:
        return []

    # Find experience section
    experience_section = _extract_section(
        text,
        headers=[
            'experience', 'work history', 'employment', 'work experience',
            'professional experience', 'relevant experience',
            'employment history', 'career history', 'professional background',
        ]
    )

    if not experience_section:
        logger.warning("No experience section found.")
        return []

    entries = []

    # Date range pattern: "Month Year - Month Year" or "Year - Year" or "Year - Present"
    date_range_pattern = re.compile(
        rf'(?:{MONTHS}\s+\d{{4}}|\d{{4}})\s*[-–—to]+\s*(?:{MONTHS}\s+\d{{4}}|\d{{4}}|[Pp]resent|[Cc]urrent|[Nn]ow)',
        re.IGNORECASE
    )

    # Simpler date pattern for just "Month Year" or "Year"
    single_date_pattern = re.compile(
        rf'(?:{MONTHS}\s+\d{{4}}|\b\d{{4}}\b)',
        re.IGNORECASE
    )

    lines = experience_section.strip().split('\n')
    current_entry = {}
    description_lines = []

    def _save_current_entry():
        nonlocal current_entry, description_lines
        if description_lines:
            current_entry['description'] = '\n'.join(description_lines).strip()
            description_lines = []
        if current_entry:
            entries.append(current_entry)
            current_entry = {}

    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue

        # Check for date range — strong indicator of a new experience entry
        date_match = date_range_pattern.search(stripped)

        # Check if this line contains a company/title indicator
        # Heuristics: a line with a date range, or a line that looks like a title
        has_date = bool(date_match)

        # Detect if this looks like a new job entry
        is_new_entry = False

        if has_date:
            is_new_entry = True
        elif (
            re.match(r'^[A-Z]', stripped)
            and len(stripped.split()) <= 10
            and not stripped.startswith(('•', '-', '–', '—', '*', '●', '○', '►', '▪', '✓', '✔'))
            and not re.match(r'^\d+\.', stripped)
        ):
            # Could be a company name or job title — check next lines for dates
            if i + 1 < len(lines):
                next_line = lines[i + 1].strip()
                if date_range_pattern.search(next_line) or single_date_pattern.search(next_line):
                    is_new_entry = True

        if is_new_entry and current_entry.get('company') or is_new_entry and current_entry.get('title'):
            _save_current_entry()

        if is_new_entry:
            if not current_entry:
                current_entry = {}

            # Extract dates
            if date_match:
                current_entry['dates'] = date_match.group(0).strip()
                # Remove the date from the line to get the remaining text
                remaining = stripped[:date_match.start()].strip().rstrip('|,–—-').strip()
                if remaining and not current_entry.get('title') and not current_entry.get('company'):
                    # Try to determine if this is a company or title
                    if _looks_like_job_title(remaining):
                        current_entry['title'] = remaining
                    else:
                        current_entry['company'] = remaining
            else:
                # No date on this line, treat it as company or title
                if _looks_like_job_title(stripped):
                    current_entry['title'] = stripped
                elif not current_entry.get('company'):
                    current_entry['company'] = stripped
                elif not current_entry.get('title'):
                    current_entry['title'] = stripped

        elif current_entry:
            # Check if this line provides missing title or company
            if not current_entry.get('title') and _looks_like_job_title(stripped):
                current_entry['title'] = stripped
            elif not current_entry.get('company') and not stripped.startswith(('•', '-', '–', '—', '*', '●', '○', '►', '▪')):
                # Check if line has dates
                if not current_entry.get('dates'):
                    dm = date_range_pattern.search(stripped)
                    if dm:
                        current_entry['dates'] = dm.group(0).strip()
                        remaining = stripped[:dm.start()].strip().rstrip('|,–—-').strip()
                        if remaining:
                            current_entry['company'] = remaining
                        continue

                if (
                    re.match(r'^[A-Z]', stripped)
                    and len(stripped.split()) <= 8
                    and not stripped.startswith(('•', '-', '–', '—', '*', '●', '○', '►', '▪'))
                ):
                    current_entry['company'] = stripped
                else:
                    description_lines.append(stripped)
            else:
                # This is a description/bullet point
                description_lines.append(stripped)

    # Save the last entry
    _save_current_entry()

    # Filter out entries without at least a company or title
    entries = [e for e in entries if e.get('company') or e.get('title')]

    # Ensure all entries have all keys
    for entry in entries:
        entry.setdefault('company', None)
        entry.setdefault('title', None)
        entry.setdefault('dates', None)
        entry.setdefault('description', None)

    logger.info(f"Extracted {len(entries)} experience entries.")
    return entries


def extract_summary(text: str) -> Optional[str]:
    """
    Extract the professional summary/objective/profile section from the resume.

    Args:
        text: The full resume text.

    Returns:
        The extracted summary string, or None if not found.
    """
    if not text:
        return None

    summary_section = _extract_section(
        text,
        headers=[
            'summary', 'professional summary', 'executive summary',
            'objective', 'career objective', 'professional objective',
            'profile', 'professional profile', 'about', 'about me',
            'overview', 'career summary', 'personal statement',
            'introduction',
        ]
    )

    if summary_section:
        # Clean up
        summary = summary_section.strip()
        # Remove bullet points if the summary is in bullet form
        summary_lines = []
        for line in summary.split('\n'):
            cleaned = re.sub(r'^[\s•\-–—\*●○►▪✓✔]+\s*', '', line.strip())
            if cleaned:
                summary_lines.append(cleaned)
        summary = ' '.join(summary_lines)
        logger.info(f"Extracted summary ({len(summary)} chars).")
        return summary

    logger.warning("No summary/objective section found.")
    return None


# ---------------------------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------------------------

def _extract_section(text: str, headers: List[str]) -> Optional[str]:
    """
    Extract a section from the resume text given possible section header names.

    Finds the section header and returns all text from below the header until
    the next section header is encountered.

    Args:
        text: The full resume text.
        headers: List of possible section header strings (lowercase).

    Returns:
        The extracted section text, or None if the section is not found.
    """
    lines = text.split('\n')

    # Build a pattern to match any of the given headers
    escaped_headers = [re.escape(h) for h in headers]
    header_pattern = re.compile(
        r'^\s*(?:' + '|'.join(escaped_headers) + r')\s*:?\s*$',
        re.IGNORECASE
    )

    # Also match headers that might have extra formatting (e.g., "== EDUCATION ==")
    decorated_header_pattern = re.compile(
        r'^\s*[=\-_*#|]*\s*(?:' + '|'.join(escaped_headers) + r')\s*[=\-_*#|]*\s*:?\s*$',
        re.IGNORECASE
    )

    # Build a pattern for ALL possible section headers (to detect end of section)
    all_section_headers = list(SECTION_HEADERS)
    all_headers_escaped = [re.escape(h) for h in all_section_headers]
    any_header_pattern = re.compile(
        r'^\s*[=\-_*#|]*\s*(?:' + '|'.join(all_headers_escaped) + r')\s*[=\-_*#|]*\s*:?\s*$',
        re.IGNORECASE
    )

    section_start = None
    for i, line in enumerate(lines):
        if header_pattern.match(line) or decorated_header_pattern.match(line):
            section_start = i + 1
            break

    if section_start is None:
        return None

    # Find the end of the section (next section header)
    section_lines = []
    for i in range(section_start, len(lines)):
        # Check if this line is a new section header
        if any_header_pattern.match(lines[i]) and i > section_start:
            break
        section_lines.append(lines[i])

    section_text = '\n'.join(section_lines).strip()
    return section_text if section_text else None


def _looks_like_job_title(text: str) -> bool:
    """
    Heuristic to determine if a text string looks like a job title.

    Args:
        text: The text to check.

    Returns:
        True if the text appears to be a job title.
    """
    title_keywords = [
        'engineer', 'developer', 'architect', 'manager', 'analyst', 'scientist',
        'designer', 'administrator', 'consultant', 'specialist', 'coordinator',
        'associate', 'intern', 'trainee', 'fellow', 'researcher', 'lead',
        'officer', 'strategist', 'evangelist', 'director', 'president',
        'chief', 'head', 'vp', 'cto', 'ceo', 'cfo', 'coo', 'cio',
        'devops', 'sre', 'qa', 'ux', 'ui', 'product', 'program',
        'technical', 'principal', 'staff', 'senior', 'junior', 'entry',
        'full-stack', 'full stack', 'frontend', 'front-end', 'front end',
        'backend', 'back-end', 'back end', 'data', 'cloud', 'mobile',
        'web', 'software', 'hardware', 'network', 'security', 'system',
        'systems', 'database', 'infrastructure', 'platform', 'reliability',
        'machine learning', 'ml', 'ai', 'artificial intelligence',
        'professor', 'lecturer', 'instructor', 'teacher', 'tutor',
        'assistant', 'executive', 'representative', 'supervisor',
        'foreman', 'technician', 'operator', 'clerk', 'secretary',
        'accountant', 'auditor', 'attorney', 'lawyer', 'paralegal',
        'nurse', 'physician', 'pharmacist', 'therapist', 'counselor',
    ]

    text_lower = text.lower()
    return any(kw in text_lower for kw in title_keywords)


# ---------------------------------------------------------------------------
# Main Parsing Function
# ---------------------------------------------------------------------------

def parse_resume(text: str, skills_db_path: str = None) -> Dict[str, Any]:
    """
    Main function to parse a resume and extract all structured information.

    Loads the skills database, calls all individual extractors, and returns
    a structured dictionary containing all extracted fields.

    Args:
        text: The full resume text.
        skills_db_path: Path to the skills_db.json file. If None, defaults
                        to 'data/skills_db.json' relative to this file's
                        parent directory.

    Returns:
        Dictionary with keys:
            - name (str or None)
            - email (str or None)
            - phone (str or None)
            - linkedin (str or None)
            - github (str or None)
            - location (str or None)
            - summary (str or None)
            - skills (list of dicts)
            - education (list of dicts)
            - experience (list of dicts)
    """
    if not text:
        logger.warning("Empty text provided to parse_resume.")
        return {
            'name': None,
            'email': None,
            'phone': None,
            'linkedin': None,
            'github': None,
            'location': None,
            'summary': None,
            'skills': [],
            'education': [],
            'experience': [],
        }

    # Determine skills database path
    if skills_db_path is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        skills_db_path = os.path.join(base_dir, 'data', 'skills_db.json')

    # Load skills database
    skills_db = load_skills_db(skills_db_path)

    # Run all extractors
    result = {
        'name': extract_name(text),
        'email': extract_email(text),
        'phone': extract_phone(text),
        'linkedin': extract_linkedin(text),
        'github': extract_github(text),
        'location': extract_location(text),
        'summary': extract_summary(text),
        'skills': extract_skills(text, skills_db),
        'education': extract_education(text),
        'experience': extract_experience(text),
    }

    logger.info(
        f"Resume parsing complete. Extracted: "
        f"name={bool(result['name'])}, email={bool(result['email'])}, "
        f"phone={bool(result['phone'])}, linkedin={bool(result['linkedin'])}, "
        f"github={bool(result['github'])}, location={bool(result['location'])}, "
        f"summary={bool(result['summary'])}, "
        f"skills={len(result['skills'])}, education={len(result['education'])}, "
        f"experience={len(result['experience'])}"
    )

    return result
