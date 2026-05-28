import os
import uuid
import time
import json

from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename

from models import db, Candidate, Skill, CandidateSkill, Education, Experience, ParseLog
from services.pdf_parser import extract_text_from_pdf
from services.docx_parser import extract_text_from_docx
from services.resume_extractor import parse_resume
from config import Config

upload_bp = Blueprint('upload', __name__)

ALLOWED_EXTENSIONS = {'pdf', 'docx'}


def allowed_file(filename):
    """Check if file has an allowed extension."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_skills_db_path():
    """Build the path to skills_db.json relative to the app root."""
    app_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(app_root, 'data', 'skills_db.json')


def extract_text(filepath, extension):
    """Extract text from a file based on its extension."""
    if extension == 'pdf':
        return extract_text_from_pdf(filepath)
    elif extension == 'docx':
        return extract_text_from_docx(filepath)
    else:
        raise ValueError(f"Unsupported file extension: {extension}")


def process_single_file(file):
    """Process a single uploaded resume file and return parsed data."""
    start_time = time.time()

    original_filename = secure_filename(file.filename)
    if not original_filename:
        raise ValueError("No filename provided")

    if not allowed_file(original_filename):
        raise ValueError(f"Invalid file type: '{original_filename}'. Only PDF and DOCX files are allowed.")

    extension = original_filename.rsplit('.', 1)[1].lower()

    # Generate a unique filename and save the file
    unique_filename = f"{uuid.uuid4().hex}.{extension}"
    upload_folder = Config.UPLOAD_FOLDER
    os.makedirs(upload_folder, exist_ok=True)
    filepath = os.path.join(upload_folder, unique_filename)
    file.save(filepath)

    try:
        # Extract text from the file
        text = extract_text(filepath, extension)

        if not text or not text.strip():
            raise ValueError("Could not extract any text from the uploaded file.")

        # Load skills database path
        skills_db_path = get_skills_db_path()

        # Parse resume to get structured data
        parsed_data = parse_resume(text, skills_db_path)

        # Create Candidate record
        candidate = Candidate(
            name=parsed_data.get('name', 'Unknown'),
            email=parsed_data.get('email'),
            phone=parsed_data.get('phone'),
            location=parsed_data.get('location'),
            summary=parsed_data.get('summary'),
            original_filename=original_filename,
            stored_filename=unique_filename,
            file_path=filepath,
            raw_text=text
        )
        db.session.add(candidate)
        db.session.flush()  # Get the candidate ID without committing

        # Process skills
        skills_data = parsed_data.get('skills', [])
        candidate_skills = []
        for skill_info in skills_data:
            if isinstance(skill_info, str):
                skill_name = skill_info
                skill_category = None
                proficiency = None
            elif isinstance(skill_info, dict):
                skill_name = skill_info.get('name', skill_info.get('skill', ''))
                skill_category = skill_info.get('category')
                proficiency = skill_info.get('proficiency')
            else:
                continue

            if not skill_name:
                continue

            # Get or create the Skill record
            skill = Skill.query.filter(
                db.func.lower(Skill.name) == skill_name.lower()
            ).first()
            if not skill:
                skill = Skill(
                    name=skill_name,
                    category=skill_category
                )
                db.session.add(skill)
                db.session.flush()

            # Create CandidateSkill association
            candidate_skill = CandidateSkill(
                candidate_id=candidate.id,
                skill_id=skill.id,
                proficiency=proficiency
            )
            db.session.add(candidate_skill)
            candidate_skills.append({
                'skill_name': skill.name,
                'category': skill.category,
                'proficiency': proficiency
            })

        # Process education
        education_data = parsed_data.get('education', [])
        education_records = []
        for edu_info in education_data:
            if isinstance(edu_info, dict):
                education = Education(
                    candidate_id=candidate.id,
                    degree=edu_info.get('degree'),
                    institution=edu_info.get('institution'),
                    field_of_study=edu_info.get('field_of_study'),
                    start_date=edu_info.get('start_date'),
                    end_date=edu_info.get('end_date'),
                    gpa=edu_info.get('gpa')
                )
                db.session.add(education)
                education_records.append({
                    'degree': education.degree,
                    'institution': education.institution,
                    'field_of_study': education.field_of_study,
                    'start_date': education.start_date,
                    'end_date': education.end_date,
                    'gpa': education.gpa
                })

        # Process experience
        experience_data = parsed_data.get('experience', [])
        experience_records = []
        for exp_info in experience_data:
            if isinstance(exp_info, dict):
                experience = Experience(
                    candidate_id=candidate.id,
                    title=exp_info.get('title'),
                    company=exp_info.get('company'),
                    location=exp_info.get('location'),
                    start_date=exp_info.get('start_date'),
                    end_date=exp_info.get('end_date'),
                    description=exp_info.get('description'),
                    is_current=exp_info.get('is_current', False)
                )
                db.session.add(experience)
                experience_records.append({
                    'title': experience.title,
                    'company': experience.company,
                    'location': experience.location,
                    'start_date': experience.start_date,
                    'end_date': experience.end_date,
                    'description': experience.description,
                    'is_current': experience.is_current
                })

        # Calculate processing time
        processing_time_ms = int((time.time() - start_time) * 1000)

        # Create ParseLog entry for success
        parse_log = ParseLog(
            candidate_id=candidate.id,
            filename=original_filename,
            status='success',
            processing_time_ms=processing_time_ms
        )
        db.session.add(parse_log)

        db.session.commit()

        # Build response
        result = candidate.to_dict()
        result['skills'] = candidate_skills
        result['education'] = education_records
        result['experience'] = experience_records
        result['processing_time_ms'] = processing_time_ms

        return result

    except Exception as e:
        db.session.rollback()

        # Calculate processing time even on failure
        processing_time_ms = int((time.time() - start_time) * 1000)

        # Create ParseLog entry for failure
        parse_log = ParseLog(
            filename=original_filename,
            status='failed',
            error_message=str(e),
            processing_time_ms=processing_time_ms
        )
        db.session.add(parse_log)
        db.session.commit()

        # Clean up the uploaded file on failure
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except OSError:
                pass

        raise


@upload_bp.route('/api/upload', methods=['POST'])
def upload_resume():
    """Handle single or multiple resume file uploads."""
    # Check for multiple files first
    uploaded_files = request.files.getlist('files')

    # Fall back to single file
    if not uploaded_files or (len(uploaded_files) == 1 and uploaded_files[0].filename == ''):
        single_file = request.files.get('file')
        if single_file and single_file.filename != '':
            uploaded_files = [single_file]
        else:
            return jsonify({
                'success': False,
                'error': 'No file provided. Use key "file" for single upload or "files" for multiple.'
            }), 400

    results = []
    errors = []

    for file in uploaded_files:
        if file.filename == '':
            continue

        try:
            result = process_single_file(file)
            results.append(result)
        except ValueError as e:
            errors.append({
                'filename': secure_filename(file.filename),
                'error': str(e)
            })
        except Exception as e:
            errors.append({
                'filename': secure_filename(file.filename),
                'error': f"Processing failed: {str(e)}"
            })

    if not results and errors:
        return jsonify({
            'success': False,
            'errors': errors,
            'message': 'All files failed to process.'
        }), 400

    response = {
        'success': True,
        'processed': len(results),
        'failed': len(errors),
        'candidates': results
    }

    if errors:
        response['errors'] = errors

    # If only one file was uploaded, also include the data at the top level for convenience
    if len(results) == 1:
        response['candidate'] = results[0]

    status_code = 200 if not errors else 207  # 207 Multi-Status if partial success
    return jsonify(response), status_code
