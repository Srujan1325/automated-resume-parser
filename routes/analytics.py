from datetime import datetime, date

from flask import Blueprint, jsonify
from sqlalchemy import func

from models import db, Candidate, Skill, CandidateSkill, Education, Experience, ParseLog

analytics_bp = Blueprint('analytics', __name__)


@analytics_bp.route('/api/dashboard', methods=['GET'])
def dashboard():
    """
    Get dashboard overview statistics.

    Returns:
      - total_candidates
      - total_skills (distinct skills across all candidates)
      - avg_skills_per_candidate
      - recent_uploads (last 10 ParseLog entries with candidate name)
      - resumes_today (count of ParseLog entries parsed today)
    """
    # Total candidates
    total_candidates = Candidate.query.count()

    # Total distinct skills across all candidates (via CandidateSkill)
    total_skills = db.session.query(
        func.count(func.distinct(CandidateSkill.skill_id))
    ).scalar() or 0

    # Average skills per candidate
    if total_candidates > 0:
        total_candidate_skills = CandidateSkill.query.count()
        avg_skills_per_candidate = round(total_candidate_skills / total_candidates, 2)
    else:
        avg_skills_per_candidate = 0.0

    # Recent uploads: last 10 ParseLog entries ordered by parsed_at desc
    recent_logs = db.session.query(
        ParseLog,
        Candidate.name
    ).outerjoin(
        Candidate, ParseLog.candidate_id == Candidate.id
    ).order_by(
        ParseLog.parsed_at.desc()
    ).limit(10).all()

    recent_uploads = []
    for log, candidate_name in recent_logs:
        recent_uploads.append({
            'id': log.id,
            'filename': log.filename,
            'status': log.status,
            'error_message': log.error_message,
            'processing_time_ms': log.processing_time_ms,
            'parsed_at': log.parsed_at.isoformat() if log.parsed_at else None,
            'candidate_name': candidate_name
        })

    # Resumes parsed today
    today_start = datetime.combine(date.today(), datetime.min.time())
    today_end = datetime.combine(date.today(), datetime.max.time())
    resumes_today = ParseLog.query.filter(
        ParseLog.parsed_at >= today_start,
        ParseLog.parsed_at <= today_end
    ).count()

    return jsonify({
        'success': True,
        'total_candidates': total_candidates,
        'total_skills': total_skills,
        'avg_skills_per_candidate': avg_skills_per_candidate,
        'recent_uploads': recent_uploads,
        'resumes_today': resumes_today
    }), 200


@analytics_bp.route('/api/analytics/skills', methods=['GET'])
def skills_analytics():
    """
    Get skill analytics.

    Returns:
      - top_skills: Top 20 skills by candidate count
      - skill_categories: Skills grouped by category with counts
    """
    # Top skills: CandidateSkill joined with Skill, grouped by skill name,
    # count candidates, ordered desc, limit 20
    top_skills_query = db.session.query(
        Skill.name,
        Skill.category,
        func.count(CandidateSkill.candidate_id).label('candidate_count')
    ).join(
        CandidateSkill, Skill.id == CandidateSkill.skill_id
    ).group_by(
        Skill.id, Skill.name, Skill.category
    ).order_by(
        func.count(CandidateSkill.candidate_id).desc()
    ).limit(20).all()

    top_skills = [
        {
            'name': skill_name,
            'category': category,
            'candidate_count': count
        }
        for skill_name, category, count in top_skills_query
    ]

    # Skill categories: group skills by category, count total skills in each
    skill_categories_query = db.session.query(
        Skill.category,
        func.count(Skill.id).label('skill_count'),
        func.count(func.distinct(CandidateSkill.candidate_id)).label('candidate_count')
    ).outerjoin(
        CandidateSkill, Skill.id == CandidateSkill.skill_id
    ).group_by(
        Skill.category
    ).order_by(
        func.count(Skill.id).desc()
    ).all()

    skill_categories = [
        {
            'category': category or 'Uncategorized',
            'skill_count': skill_count,
            'candidate_count': candidate_count
        }
        for category, skill_count, candidate_count in skill_categories_query
    ]

    return jsonify({
        'success': True,
        'top_skills': top_skills,
        'skill_categories': skill_categories
    }), 200


@analytics_bp.route('/api/analytics/education', methods=['GET'])
def education_analytics():
    """
    Get education analytics.

    Returns:
      - degree_distribution: Education grouped by degree with count
      - top_institutions: Top 10 institutions by candidate count
      - field_distribution: Education grouped by field_of_study with count
    """
    # Degree distribution: group Education by degree, count
    degree_distribution_query = db.session.query(
        Education.degree,
        func.count(Education.id).label('count')
    ).filter(
        Education.degree.isnot(None),
        Education.degree != ''
    ).group_by(
        Education.degree
    ).order_by(
        func.count(Education.id).desc()
    ).all()

    degree_distribution = [
        {
            'degree': degree,
            'count': count
        }
        for degree, count in degree_distribution_query
    ]

    # Top institutions: group by institution, count, top 10
    top_institutions_query = db.session.query(
        Education.institution,
        func.count(Education.id).label('count')
    ).filter(
        Education.institution.isnot(None),
        Education.institution != ''
    ).group_by(
        Education.institution
    ).order_by(
        func.count(Education.id).desc()
    ).limit(10).all()

    top_institutions = [
        {
            'institution': institution,
            'count': count
        }
        for institution, count in top_institutions_query
    ]

    # Field of study distribution: group by field_of_study, count
    field_distribution_query = db.session.query(
        Education.field_of_study,
        func.count(Education.id).label('count')
    ).filter(
        Education.field_of_study.isnot(None),
        Education.field_of_study != ''
    ).group_by(
        Education.field_of_study
    ).order_by(
        func.count(Education.id).desc()
    ).all()

    field_distribution = [
        {
            'field_of_study': field,
            'count': count
        }
        for field, count in field_distribution_query
    ]

    return jsonify({
        'success': True,
        'degree_distribution': degree_distribution,
        'top_institutions': top_institutions,
        'field_distribution': field_distribution
    }), 200


@analytics_bp.route('/api/analytics/experience', methods=['GET'])
def experience_analytics():
    """
    Get experience analytics.

    Returns:
      - top_companies: Top 10 companies by candidate count
      - job_title_distribution: Top 10 job titles by count
      - avg_experience_per_candidate: Average number of experience entries per candidate
    """
    # Top companies: group Experience by company, count, top 10
    top_companies_query = db.session.query(
        Experience.company,
        func.count(Experience.id).label('count'),
        func.count(func.distinct(Experience.candidate_id)).label('candidate_count')
    ).filter(
        Experience.company.isnot(None),
        Experience.company != ''
    ).group_by(
        Experience.company
    ).order_by(
        func.count(Experience.id).desc()
    ).limit(10).all()

    top_companies = [
        {
            'company': company,
            'count': count,
            'candidate_count': candidate_count
        }
        for company, count, candidate_count in top_companies_query
    ]

    # Job title distribution: group by title, count, top 10
    job_title_distribution_query = db.session.query(
        Experience.title,
        func.count(Experience.id).label('count')
    ).filter(
        Experience.title.isnot(None),
        Experience.title != ''
    ).group_by(
        Experience.title
    ).order_by(
        func.count(Experience.id).desc()
    ).limit(10).all()

    job_title_distribution = [
        {
            'title': title,
            'count': count
        }
        for title, count in job_title_distribution_query
    ]

    # Average experience entries per candidate
    total_candidates = Candidate.query.count()
    total_experience_entries = Experience.query.count()

    if total_candidates > 0:
        avg_experience_per_candidate = round(total_experience_entries / total_candidates, 2)
    else:
        avg_experience_per_candidate = 0.0

    # Experience count per candidate breakdown
    experience_per_candidate_query = db.session.query(
        func.count(Experience.id).label('exp_count'),
        func.count(func.distinct(Experience.candidate_id)).label('candidate_count')
    ).group_by(
        Experience.candidate_id
    ).all()

    experience_distribution = [
        {
            'experience_count': exp_count,
            'candidates': cand_count
        }
        for exp_count, cand_count in experience_per_candidate_query
    ]

    return jsonify({
        'success': True,
        'top_companies': top_companies,
        'job_title_distribution': job_title_distribution,
        'avg_experience_per_candidate': avg_experience_per_candidate,
        'total_experience_entries': total_experience_entries,
        'experience_distribution': experience_distribution
    }), 200
