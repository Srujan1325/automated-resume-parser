import os
import io
import csv

from flask import Blueprint, request, jsonify, send_from_directory, make_response
from models import db, Candidate, Skill, CandidateSkill, Education, Experience, ParseLog
from config import Config

candidates_bp = Blueprint('candidates', __name__)


@candidates_bp.route('/api/candidates', methods=['GET'])
def list_candidates():
    """
    List all candidates with optional filtering.

    Query params:
      - search: search by name or email (LIKE match)
      - skills: comma-separated skill names to filter by
      - min_experience: minimum number of experience entries
      - education_level: filter by degree (LIKE match)
    """
    search = request.args.get('search', '').strip()
    skills_param = request.args.get('skills', '').strip()
    min_experience = request.args.get('min_experience', type=int)
    education_level = request.args.get('education_level', '').strip()

    # Start with base query
    query = Candidate.query

    # Search filter: name or email LIKE
    if search:
        search_pattern = f"%{search}%"
        query = query.filter(
            db.or_(
                Candidate.name.ilike(search_pattern),
                Candidate.email.ilike(search_pattern)
            )
        )

    # Skills filter: join CandidateSkill and Skill, filter by skill names
    if skills_param:
        skill_names = [s.strip().lower() for s in skills_param.split(',') if s.strip()]
        if skill_names:
            query = query.join(CandidateSkill, Candidate.id == CandidateSkill.candidate_id) \
                         .join(Skill, CandidateSkill.skill_id == Skill.id) \
                         .filter(db.func.lower(Skill.name).in_(skill_names)) \
                         .group_by(Candidate.id) \
                         .having(db.func.count(db.distinct(Skill.id)) >= len(skill_names))

    # Education level filter: join Education, filter by degree LIKE
    if education_level:
        education_pattern = f"%{education_level}%"
        edu_subquery = db.session.query(Education.candidate_id).filter(
            Education.degree.ilike(education_pattern)
        ).distinct().subquery()
        query = query.filter(Candidate.id.in_(db.session.query(edu_subquery.c.candidate_id)))

    # Min experience filter: filter by count of experience entries
    if min_experience is not None and min_experience > 0:
        exp_count_subquery = db.session.query(
            Experience.candidate_id,
            db.func.count(Experience.id).label('exp_count')
        ).group_by(Experience.candidate_id).having(
            db.func.count(Experience.id) >= min_experience
        ).subquery()
        query = query.filter(Candidate.id.in_(
            db.session.query(exp_count_subquery.c.candidate_id)
        ))

    # Order by created_at descending
    query = query.order_by(Candidate.created_at.desc())

    candidates = query.all()

    # Build response with counts
    results = []
    for candidate in candidates:
        candidate_dict = candidate.to_dict()

        # Count skills for this candidate
        skill_count = CandidateSkill.query.filter_by(candidate_id=candidate.id).count()
        # Count experience entries
        experience_count = Experience.query.filter_by(candidate_id=candidate.id).count()
        # Count education entries
        education_count = Education.query.filter_by(candidate_id=candidate.id).count()

        candidate_dict['skill_count'] = skill_count
        candidate_dict['experience_count'] = experience_count
        candidate_dict['education_count'] = education_count

        results.append(candidate_dict)

    return jsonify({
        'success': True,
        'total': len(results),
        'candidates': results
    }), 200


@candidates_bp.route('/api/candidates/<int:id>', methods=['GET'])
def get_candidate(id):
    """Get a single candidate by ID with all related data."""
    candidate = Candidate.query.get_or_404(id, description=f"Candidate with ID {id} not found.")

    candidate_dict = candidate.to_dict()

    # Fetch skills via CandidateSkill join
    candidate_skills = db.session.query(
        Skill.id,
        Skill.name,
        Skill.category,
        CandidateSkill.proficiency
    ).join(
        CandidateSkill, Skill.id == CandidateSkill.skill_id
    ).filter(
        CandidateSkill.candidate_id == candidate.id
    ).all()

    candidate_dict['skills'] = [
        {
            'id': cs.id,
            'name': cs.name,
            'category': cs.category,
            'proficiency': cs.proficiency
        }
        for cs in candidate_skills
    ]

    # Fetch education records
    education_records = Education.query.filter_by(candidate_id=candidate.id).all()
    candidate_dict['education'] = [
        {
            'id': edu.id,
            'degree': edu.degree,
            'institution': edu.institution,
            'field_of_study': edu.field_of_study,
            'start_date': edu.start_date,
            'end_date': edu.end_date,
            'gpa': edu.gpa
        }
        for edu in education_records
    ]

    # Fetch experience records
    experience_records = Experience.query.filter_by(candidate_id=candidate.id).all()
    candidate_dict['experience'] = [
        {
            'id': exp.id,
            'title': exp.title,
            'company': exp.company,
            'location': exp.location,
            'start_date': exp.start_date,
            'end_date': exp.end_date,
            'description': exp.description,
            'is_current': exp.is_current
        }
        for exp in experience_records
    ]

    return jsonify({
        'success': True,
        'candidate': candidate_dict
    }), 200


@candidates_bp.route('/api/candidates/<int:id>', methods=['DELETE'])
def delete_candidate(id):
    """Delete a candidate and all associated records."""
    candidate = Candidate.query.get_or_404(id, description=f"Candidate with ID {id} not found.")

    candidate_name = candidate.name
    file_path = candidate.file_path

    try:
        # Delete CandidateSkill records
        CandidateSkill.query.filter_by(candidate_id=candidate.id).delete()

        # Delete Education records
        Education.query.filter_by(candidate_id=candidate.id).delete()

        # Delete Experience records
        Experience.query.filter_by(candidate_id=candidate.id).delete()

        # Delete ParseLog entries
        ParseLog.query.filter_by(candidate_id=candidate.id).delete()

        # Delete the candidate
        db.session.delete(candidate)
        db.session.commit()

        # Delete the uploaded file from disk if it exists
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass  # File deletion failure is not critical

        return jsonify({
            'success': True,
            'message': f"Candidate '{candidate_name}' (ID: {id}) and all associated records deleted successfully."
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': f"Failed to delete candidate: {str(e)}"
        }), 500


@candidates_bp.route('/api/candidates/<int:id>/download', methods=['GET'])
def download_resume(id):
    """Download the original resume file for a candidate."""
    candidate = Candidate.query.get_or_404(id, description=f"Candidate with ID {id} not found.")

    if not candidate.stored_filename:
        return jsonify({
            'success': False,
            'error': 'No resume file associated with this candidate.'
        }), 404

    upload_folder = Config.UPLOAD_FOLDER
    file_path = os.path.join(upload_folder, candidate.stored_filename)

    if not os.path.exists(file_path):
        return jsonify({
            'success': False,
            'error': 'Resume file not found on server.'
        }), 404

    download_name = candidate.original_filename or candidate.stored_filename

    return send_from_directory(
        upload_folder,
        candidate.stored_filename,
        as_attachment=True,
        download_name=download_name
    )


@candidates_bp.route('/api/candidates/export', methods=['GET'])
def export_candidates():
    """Export all candidates as a downloadable CSV file."""
    candidates = Candidate.query.order_by(Candidate.created_at.desc()).all()

    # Create CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)

    # Write header
    writer.writerow([
        'Name', 'Email', 'Phone', 'Location',
        'Skills', 'Education', 'Experience', 'Parsed At'
    ])

    for candidate in candidates:
        # Get skills as comma-separated string
        candidate_skills = db.session.query(Skill.name).join(
            CandidateSkill, Skill.id == CandidateSkill.skill_id
        ).filter(
            CandidateSkill.candidate_id == candidate.id
        ).all()
        skills_str = ', '.join([s.name for s in candidate_skills])

        # Get education as formatted string
        education_records = Education.query.filter_by(candidate_id=candidate.id).all()
        education_parts = []
        for edu in education_records:
            parts = []
            if edu.degree:
                parts.append(edu.degree)
            if edu.field_of_study:
                parts.append(f"in {edu.field_of_study}")
            if edu.institution:
                parts.append(f"from {edu.institution}")
            education_parts.append(' '.join(parts) if parts else 'N/A')
        education_str = '; '.join(education_parts) if education_parts else ''

        # Get experience as formatted string
        experience_records = Experience.query.filter_by(candidate_id=candidate.id).all()
        experience_parts = []
        for exp in experience_records:
            parts = []
            if exp.title:
                parts.append(exp.title)
            if exp.company:
                parts.append(f"at {exp.company}")
            if exp.start_date and exp.end_date:
                parts.append(f"({exp.start_date} - {exp.end_date})")
            elif exp.start_date:
                parts.append(f"({exp.start_date} - Present)")
            experience_parts.append(' '.join(parts) if parts else 'N/A')
        experience_str = '; '.join(experience_parts) if experience_parts else ''

        # Format parsed_at timestamp
        parsed_at = candidate.created_at.strftime('%Y-%m-%d %H:%M:%S') if candidate.created_at else ''

        writer.writerow([
            candidate.name or '',
            candidate.email or '',
            candidate.phone or '',
            candidate.location or '',
            skills_str,
            education_str,
            experience_str,
            parsed_at
        ])

    # Build the response
    csv_content = output.getvalue()
    output.close()

    response = make_response(csv_content)
    response.headers['Content-Type'] = 'text/csv; charset=utf-8'
    response.headers['Content-Disposition'] = 'attachment; filename=candidates_export.csv'

    return response
