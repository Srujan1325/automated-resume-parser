from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Candidate(db.Model):
    """Stores parsed candidate information extracted from resumes."""

    __tablename__ = 'candidate'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(200), nullable=True)
    phone = db.Column(db.String(50), nullable=True)
    location = db.Column(db.String(200), nullable=True)
    linkedin_url = db.Column(db.String(500), nullable=True)
    github_url = db.Column(db.String(500), nullable=True)
    summary = db.Column(db.Text, nullable=True)
    resume_filename = db.Column(db.String(300), nullable=True)
    original_filename = db.Column(db.String(300), nullable=True)
    file_type = db.Column(db.String(10), nullable=True)
    raw_text = db.Column(db.Text, nullable=True)
    parsed_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    skills = db.relationship('CandidateSkill', backref='candidate', lazy=True, cascade='all, delete-orphan')
    education = db.relationship('Education', backref='candidate', lazy=True, cascade='all, delete-orphan')
    experience = db.relationship('Experience', backref='candidate', lazy=True, cascade='all, delete-orphan')
    parse_logs = db.relationship('ParseLog', backref='candidate', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'phone': self.phone,
            'location': self.location,
            'linkedin_url': self.linkedin_url,
            'github_url': self.github_url,
            'summary': self.summary,
            'resume_filename': self.resume_filename,
            'original_filename': self.original_filename,
            'file_type': self.file_type,
            'raw_text': self.raw_text,
            'parsed_at': self.parsed_at.isoformat() if self.parsed_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'skills': [cs.skill.to_dict() for cs in self.skills if cs.skill],
            'education': [e.to_dict() for e in self.education],
            'experience': [exp.to_dict() for exp in self.experience],
        }


class Skill(db.Model):
    """Stores unique skills with categories."""

    __tablename__ = 'skill'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    category = db.Column(db.String(50), nullable=True)  # technical, soft, language, tool, framework

    # Relationships
    candidate_skills = db.relationship('CandidateSkill', backref='skill', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'category': self.category,
        }


class CandidateSkill(db.Model):
    """Association table linking candidates to their skills."""

    __tablename__ = 'candidate_skill'

    id = db.Column(db.Integer, primary_key=True)
    candidate_id = db.Column(db.Integer, db.ForeignKey('candidate.id'), nullable=False)
    skill_id = db.Column(db.Integer, db.ForeignKey('skill.id'), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'candidate_id': self.candidate_id,
            'skill_id': self.skill_id,
        }


class Education(db.Model):
    """Stores education history for a candidate."""

    __tablename__ = 'education'

    id = db.Column(db.Integer, primary_key=True)
    candidate_id = db.Column(db.Integer, db.ForeignKey('candidate.id'), nullable=False)
    degree = db.Column(db.String(200), nullable=True)
    field_of_study = db.Column(db.String(200), nullable=True)
    institution = db.Column(db.String(300), nullable=True)
    start_year = db.Column(db.Integer, nullable=True)
    end_year = db.Column(db.Integer, nullable=True)
    gpa = db.Column(db.Float, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'candidate_id': self.candidate_id,
            'degree': self.degree,
            'field_of_study': self.field_of_study,
            'institution': self.institution,
            'start_year': self.start_year,
            'end_year': self.end_year,
            'gpa': self.gpa,
        }


class Experience(db.Model):
    """Stores work experience entries for a candidate."""

    __tablename__ = 'experience'

    id = db.Column(db.Integer, primary_key=True)
    candidate_id = db.Column(db.Integer, db.ForeignKey('candidate.id'), nullable=False)
    company = db.Column(db.String(300), nullable=True)
    title = db.Column(db.String(200), nullable=True)
    start_date = db.Column(db.String(50), nullable=True)
    end_date = db.Column(db.String(50), nullable=True)
    is_current = db.Column(db.Boolean, default=False)
    description = db.Column(db.Text, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'candidate_id': self.candidate_id,
            'company': self.company,
            'title': self.title,
            'start_date': self.start_date,
            'end_date': self.end_date,
            'is_current': self.is_current,
            'description': self.description,
        }


class ParseLog(db.Model):
    """Logs each resume parsing attempt with status and timing."""

    __tablename__ = 'parse_log'

    id = db.Column(db.Integer, primary_key=True)
    candidate_id = db.Column(db.Integer, db.ForeignKey('candidate.id'), nullable=True)
    filename = db.Column(db.String(300), nullable=True)
    file_type = db.Column(db.String(10), nullable=True)
    file_size = db.Column(db.Integer, nullable=True)
    status = db.Column(db.String(20), nullable=False, default='success')  # success, failed, partial
    error_message = db.Column(db.Text, nullable=True)
    processing_time_ms = db.Column(db.Integer, nullable=True)
    parsed_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            'id': self.id,
            'candidate_id': self.candidate_id,
            'filename': self.filename,
            'file_type': self.file_type,
            'file_size': self.file_size,
            'status': self.status,
            'error_message': self.error_message,
            'processing_time_ms': self.processing_time_ms,
            'parsed_at': self.parsed_at.isoformat() if self.parsed_at else None,
        }
