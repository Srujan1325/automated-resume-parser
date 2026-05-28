"""
Skill Matcher Service
Utilities for matching, categorizing, and estimating proficiency of skills
found in resume text against a skills database.
"""

import json
import re
import logging
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


def load_skills_db(filepath: str) -> Dict[str, List[str]]:
    """
    Load skills database from a JSON file.

    Args:
        filepath: Path to the skills_db.json file.

    Returns:
        Dictionary mapping category names to lists of skill names.
        Returns empty dict on error.
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            skills_db = json.load(f)

        total_skills = sum(len(skills) for skills in skills_db.values())
        logger.info(f"Loaded {total_skills} skills across {len(skills_db)} categories from '{filepath}'.")
        return skills_db

    except FileNotFoundError:
        logger.error(f"Skills database file not found: '{filepath}'")
        return {}
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in skills database '{filepath}': {e}")
        return {}
    except Exception as e:
        logger.error(f"Unexpected error loading skills database: {e}")
        return {}


def match_skills(text: str, skills_db: Dict[str, List[str]]) -> List[str]:
    """
    Match skills from the database against the resume text using word boundary
    aware regex matching.

    Handles multi-word skills (e.g., 'Ruby on Rails', 'Machine Learning')
    and avoids partial matches (e.g., 'C' should not match 'CSS').

    Args:
        text: The resume text to search for skills.
        skills_db: Dictionary mapping category names to lists of skill names.

    Returns:
        List of matched skill names (deduplicated, preserving original casing
        from the database).
    """
    if not text or not skills_db:
        return []

    matched_skills = []
    seen_lower = set()

    # Flatten all skills and sort by length descending so longer/multi-word
    # skills are matched before shorter ones (e.g., 'Machine Learning' before 'Learning')
    all_skills = []
    for category, skills in skills_db.items():
        for skill in skills:
            all_skills.append(skill)

    all_skills.sort(key=lambda s: len(s), reverse=True)

    for skill in all_skills:
        skill_lower = skill.lower()
        if skill_lower in seen_lower:
            continue

        # Escape special regex characters in the skill name
        escaped_skill = re.escape(skill)

        # Build word-boundary-aware pattern
        # For skills starting/ending with special characters (e.g., C++, C#, F#),
        # we need to handle boundaries differently
        if re.match(r'^[a-zA-Z]', skill) and re.search(r'[a-zA-Z]$', skill):
            # Standard word boundary for skills that start and end with letters
            pattern = re.compile(r'\b' + escaped_skill + r'\b', re.IGNORECASE)
        elif re.match(r'^[a-zA-Z]', skill):
            # Skill starts with a letter but ends with non-letter (e.g., C++, C#, Vue.js)
            pattern = re.compile(r'\b' + escaped_skill + r'(?![a-zA-Z])', re.IGNORECASE)
        elif re.search(r'[a-zA-Z]$', skill):
            # Skill starts with non-letter but ends with a letter (e.g., .NET)
            pattern = re.compile(r'(?<![a-zA-Z])' + escaped_skill + r'\b', re.IGNORECASE)
        else:
            # Both ends are non-letter characters
            pattern = re.compile(r'(?<![a-zA-Z])' + escaped_skill + r'(?![a-zA-Z])', re.IGNORECASE)

        if pattern.search(text):
            matched_skills.append(skill)
            seen_lower.add(skill_lower)
            logger.debug(f"Matched skill: '{skill}'")

    logger.info(f"Matched {len(matched_skills)} skills from the database.")
    return matched_skills


def categorize_skills(matched_skills: List[str], skills_db: Dict[str, List[str]]) -> Dict[str, List[str]]:
    """
    Group matched skills by their category from the skills database.

    Args:
        matched_skills: List of matched skill names.
        skills_db: Dictionary mapping category names to lists of skill names.

    Returns:
        Dictionary mapping category names to lists of matched skill names
        belonging to that category. Only categories with at least one match
        are included.
    """
    if not matched_skills or not skills_db:
        return {}

    # Build a reverse lookup: skill_name_lower -> (original_skill_name, category)
    skill_to_category = {}
    for category, skills in skills_db.items():
        for skill in skills:
            skill_to_category[skill.lower()] = category

    categorized = {}
    for skill in matched_skills:
        category = skill_to_category.get(skill.lower())
        if category:
            if category not in categorized:
                categorized[category] = []
            categorized[category].append(skill)
        else:
            # Skill not found in any category — group under 'other'
            if "other" not in categorized:
                categorized["other"] = []
            categorized["other"].append(skill)

    logger.info(f"Categorized {len(matched_skills)} skills into {len(categorized)} categories.")
    return categorized


def estimate_proficiency(text: str, skill_name: str) -> str:
    """
    Estimate proficiency level for a given skill based on contextual clues
    found in the resume text.

    Proficiency levels:
        - 'expert': Strong indicators like 'expert in', 'extensive experience',
          '8+ years', '10+ years', 'led', 'architected'
        - 'advanced': Indicators like 'advanced', 'proficient', 'strong',
          '5+ years', '6+ years', '7+ years', 'deep knowledge'
        - 'intermediate': Indicators like 'experience with', 'worked with',
          '2-4 years', 'solid understanding'
        - 'beginner': Indicators like 'familiar with', 'basic knowledge',
          'exposure to', 'learning', 'coursework'
        - 'unknown': No contextual clues found

    Args:
        text: The resume text to analyze.
        skill_name: The name of the skill to estimate proficiency for.

    Returns:
        Proficiency level string: 'expert', 'advanced', 'intermediate',
        'beginner', or 'unknown'.
    """
    if not text or not skill_name:
        return "unknown"

    escaped_skill = re.escape(skill_name)
    text_lower = text.lower()
    skill_lower = skill_name.lower()

    # Expert-level patterns
    expert_patterns = [
        rf'expert\s+(?:in\s+|with\s+)?{escaped_skill}',
        rf'{escaped_skill}\s+expert',
        rf'(?:8|9|10|11|12|13|14|15|16|17|18|19|20)\+?\s+years?\s+(?:of\s+)?(?:experience\s+)?(?:in\s+|with\s+)?{escaped_skill}',
        rf'extensive\s+experience\s+(?:in\s+|with\s+)?{escaped_skill}',
        rf'(?:led|architected|designed)\s+.*{escaped_skill}',
        rf'{escaped_skill}\s+(?:architect|lead|principal)',
        rf'mastery\s+(?:of\s+|in\s+)?{escaped_skill}',
        rf'deep\s+expertise\s+(?:in\s+|with\s+)?{escaped_skill}',
    ]

    # Advanced-level patterns
    advanced_patterns = [
        rf'advanced\s+(?:knowledge\s+(?:of|in)\s+)?{escaped_skill}',
        rf'{escaped_skill}\s+advanced',
        rf'proficient\s+(?:in\s+|with\s+)?{escaped_skill}',
        rf'strong\s+(?:experience\s+(?:in|with)\s+|knowledge\s+(?:of|in)\s+)?{escaped_skill}',
        rf'(?:5|6|7)\+?\s+years?\s+(?:of\s+)?(?:experience\s+)?(?:in\s+|with\s+)?{escaped_skill}',
        rf'deep\s+knowledge\s+(?:of\s+|in\s+)?{escaped_skill}',
        rf'highly\s+skilled\s+(?:in\s+|with\s+)?{escaped_skill}',
        rf'{escaped_skill}\s+proficiency',
    ]

    # Intermediate-level patterns
    intermediate_patterns = [
        rf'experience\s+(?:in\s+|with\s+)?{escaped_skill}',
        rf'{escaped_skill}\s+experience',
        rf'(?:worked|working)\s+with\s+{escaped_skill}',
        rf'(?:2|3|4)\+?\s+years?\s+(?:of\s+)?(?:experience\s+)?(?:in\s+|with\s+)?{escaped_skill}',
        rf'solid\s+(?:understanding|knowledge)\s+(?:of\s+|in\s+)?{escaped_skill}',
        rf'competent\s+(?:in\s+|with\s+)?{escaped_skill}',
        rf'hands-on\s+(?:experience\s+(?:with|in)\s+)?{escaped_skill}',
        rf'(?:developed|built|implemented|created)\s+.*{escaped_skill}',
        rf'intermediate\s+(?:knowledge\s+(?:of|in)\s+)?{escaped_skill}',
    ]

    # Beginner-level patterns
    beginner_patterns = [
        rf'familiar\s+with\s+{escaped_skill}',
        rf'basic\s+(?:knowledge|understanding)\s+(?:of\s+|in\s+)?{escaped_skill}',
        rf'exposure\s+to\s+{escaped_skill}',
        rf'(?:learning|studying)\s+{escaped_skill}',
        rf'coursework\s+(?:in\s+|on\s+)?{escaped_skill}',
        rf'beginner\s+(?:in\s+|with\s+)?{escaped_skill}',
        rf'introduct(?:ion|ory)\s+(?:to\s+)?{escaped_skill}',
        rf'(?:1|one)\s+year?\s+(?:of\s+)?(?:experience\s+)?(?:in\s+|with\s+)?{escaped_skill}',
        rf'some\s+experience\s+(?:with\s+|in\s+)?{escaped_skill}',
    ]

    # Check patterns in order of proficiency (highest first)
    for pattern in expert_patterns:
        if re.search(pattern, text_lower, re.IGNORECASE):
            logger.debug(f"Estimated proficiency for '{skill_name}': expert")
            return "expert"

    for pattern in advanced_patterns:
        if re.search(pattern, text_lower, re.IGNORECASE):
            logger.debug(f"Estimated proficiency for '{skill_name}': advanced")
            return "advanced"

    for pattern in intermediate_patterns:
        if re.search(pattern, text_lower, re.IGNORECASE):
            logger.debug(f"Estimated proficiency for '{skill_name}': intermediate")
            return "intermediate"

    for pattern in beginner_patterns:
        if re.search(pattern, text_lower, re.IGNORECASE):
            logger.debug(f"Estimated proficiency for '{skill_name}': beginner")
            return "beginner"

    logger.debug(f"No proficiency clues found for '{skill_name}', returning 'unknown'.")
    return "unknown"
