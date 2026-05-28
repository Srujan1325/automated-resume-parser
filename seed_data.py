"""Populate the database with 5 realistic sample candidates."""

from datetime import datetime, timezone

from app import app
from models import db, Candidate, Skill, CandidateSkill, Education, Experience, ParseLog


# ---------------------------------------------------------------------------
# Helper: get or create a Skill record
# ---------------------------------------------------------------------------

def get_or_create_skill(name: str, category: str) -> Skill:
    """Return an existing Skill or create a new one."""
    skill = Skill.query.filter_by(name=name).first()
    if skill is None:
        skill = Skill(name=name, category=category)
        db.session.add(skill)
        db.session.flush()  # ensure id is available
    return skill


# ---------------------------------------------------------------------------
# Candidate data
# ---------------------------------------------------------------------------

CANDIDATES = [
    {
        'name': 'John Chen',
        'email': 'john.chen@email.com',
        'phone': '+1 (415) 555-0142',
        'location': 'San Francisco, CA',
        'linkedin_url': 'https://linkedin.com/in/johnchen',
        'github_url': 'https://github.com/johnchen',
        'summary': (
            'Experienced Software Engineer with 6+ years building scalable '
            'backend services and cloud-native applications. Passionate about '
            'clean architecture, test-driven development, and DevOps practices.'
        ),
        'resume_filename': 'john_chen_resume.pdf',
        'original_filename': 'John_Chen_Resume.pdf',
        'file_type': 'pdf',
        'skills': [
            ('Python', 'technical'), ('Java', 'technical'), ('Go', 'technical'),
            ('React', 'framework'), ('Docker', 'tool'), ('Kubernetes', 'tool'),
            ('AWS', 'tool'), ('PostgreSQL', 'technical'), ('Redis', 'technical'),
            ('Git', 'tool'), ('CI/CD', 'tool'), ('REST APIs', 'technical'),
            ('Microservices', 'technical'), ('Agile', 'soft'),
            ('Problem Solving', 'soft'),
        ],
        'education': [
            {
                'degree': 'Master of Science',
                'field_of_study': 'Computer Science',
                'institution': 'Stanford University',
                'start_year': 2015,
                'end_year': 2017,
                'gpa': 3.9,
            },
            {
                'degree': 'Bachelor of Science',
                'field_of_study': 'Computer Engineering',
                'institution': 'University of California, Berkeley',
                'start_year': 2011,
                'end_year': 2015,
                'gpa': 3.7,
            },
        ],
        'experience': [
            {
                'company': 'Stripe',
                'title': 'Senior Software Engineer',
                'start_date': '2021-03',
                'end_date': None,
                'is_current': True,
                'description': (
                    'Lead backend team building payment processing microservices '
                    'handling 10M+ transactions daily. Reduced API latency by 40% '
                    'through caching strategies and query optimisation.'
                ),
            },
            {
                'company': 'Dropbox',
                'title': 'Software Engineer',
                'start_date': '2018-06',
                'end_date': '2021-02',
                'is_current': False,
                'description': (
                    'Developed and maintained file synchronisation services in '
                    'Python and Go. Implemented distributed task queue processing '
                    '500K+ jobs per hour.'
                ),
            },
            {
                'company': 'Google',
                'title': 'Software Engineering Intern',
                'start_date': '2016-06',
                'end_date': '2016-09',
                'is_current': False,
                'description': (
                    'Built internal tooling for the Cloud Platform team using '
                    'Java and Angular. Automated deployment pipelines reducing '
                    'release cycle time by 30%.'
                ),
            },
        ],
    },
    {
        'name': 'Sarah Johnson',
        'email': 'sarah.johnson@datamail.com',
        'phone': '+1 (617) 555-0198',
        'location': 'Boston, MA',
        'linkedin_url': 'https://linkedin.com/in/sarahjohnson',
        'github_url': 'https://github.com/sarahjohnson-ds',
        'summary': (
            'Data Scientist with 5 years of experience in machine learning, '
            'statistical modelling, and data-driven decision-making. Skilled at '
            'translating complex analyses into actionable business insights.'
        ),
        'resume_filename': 'sarah_johnson_resume.pdf',
        'original_filename': 'Sarah_Johnson_CV.pdf',
        'file_type': 'pdf',
        'skills': [
            ('Python', 'technical'), ('R', 'technical'), ('SQL', 'technical'),
            ('TensorFlow', 'framework'), ('PyTorch', 'framework'),
            ('Pandas', 'framework'), ('NumPy', 'framework'),
            ('Scikit-learn', 'framework'), ('Tableau', 'tool'),
            ('Jupyter', 'tool'), ('AWS SageMaker', 'tool'),
            ('Statistical Modelling', 'technical'),
            ('Data Visualisation', 'technical'),
            ('Communication', 'soft'), ('Critical Thinking', 'soft'),
        ],
        'education': [
            {
                'degree': 'Master of Science',
                'field_of_study': 'Data Science',
                'institution': 'Massachusetts Institute of Technology',
                'start_year': 2017,
                'end_year': 2019,
                'gpa': 3.95,
            },
            {
                'degree': 'Bachelor of Science',
                'field_of_study': 'Mathematics',
                'institution': 'University of Michigan',
                'start_year': 2013,
                'end_year': 2017,
                'gpa': 3.8,
            },
        ],
        'experience': [
            {
                'company': 'Netflix',
                'title': 'Senior Data Scientist',
                'start_date': '2022-01',
                'end_date': None,
                'is_current': True,
                'description': (
                    'Develop recommendation algorithms improving content '
                    'engagement by 15%. Build A/B testing frameworks used across '
                    'multiple product teams.'
                ),
            },
            {
                'company': 'Wayfair',
                'title': 'Data Scientist',
                'start_date': '2019-07',
                'end_date': '2021-12',
                'is_current': False,
                'description': (
                    'Built demand forecasting models reducing inventory waste by '
                    '22%. Created interactive dashboards in Tableau for '
                    'executive decision-making.'
                ),
            },
        ],
    },
    {
        'name': 'Alex Rivera',
        'email': 'alex.rivera@webdev.io',
        'phone': '+1 (212) 555-0167',
        'location': 'New York, NY',
        'linkedin_url': 'https://linkedin.com/in/alexrivera',
        'github_url': 'https://github.com/alexrivera-ui',
        'summary': (
            'Creative Frontend Developer with 4+ years of experience crafting '
            'responsive, accessible, and performant web applications. Advocate '
            'for design systems and component-driven development.'
        ),
        'resume_filename': 'alex_rivera_resume.docx',
        'original_filename': 'Alex_Rivera_Resume.docx',
        'file_type': 'docx',
        'skills': [
            ('JavaScript', 'technical'), ('TypeScript', 'technical'),
            ('HTML', 'technical'), ('CSS', 'technical'),
            ('React', 'framework'), ('Vue.js', 'framework'),
            ('Next.js', 'framework'), ('Sass', 'tool'),
            ('Webpack', 'tool'), ('Figma', 'tool'),
            ('Jest', 'tool'), ('Cypress', 'tool'),
            ('Accessibility (WCAG)', 'technical'),
            ('Responsive Design', 'technical'),
            ('Teamwork', 'soft'), ('Creativity', 'soft'),
        ],
        'education': [
            {
                'degree': 'Bachelor of Fine Arts',
                'field_of_study': 'Interactive Media',
                'institution': 'New York University',
                'start_year': 2015,
                'end_year': 2019,
                'gpa': 3.6,
            },
        ],
        'experience': [
            {
                'company': 'Shopify',
                'title': 'Frontend Developer',
                'start_date': '2021-09',
                'end_date': None,
                'is_current': True,
                'description': (
                    'Build and maintain merchant-facing dashboard components '
                    'using React and TypeScript. Improved Lighthouse performance '
                    'scores from 65 to 94 across key pages.'
                ),
            },
            {
                'company': 'BuzzFeed',
                'title': 'Junior Frontend Developer',
                'start_date': '2019-08',
                'end_date': '2021-08',
                'is_current': False,
                'description': (
                    'Developed interactive quiz and article templates reaching '
                    '50M+ monthly users. Implemented A/B testing components and '
                    'analytics tracking.'
                ),
            },
        ],
    },
    {
        'name': 'Emily Watson',
        'email': 'emily.watson@pmconsult.com',
        'phone': '+1 (312) 555-0234',
        'location': 'Chicago, IL',
        'linkedin_url': 'https://linkedin.com/in/emilywatson-pm',
        'github_url': None,
        'summary': (
            'PMP-certified Project Manager with 8 years of experience leading '
            'cross-functional teams in agile environments. Track record of '
            'delivering complex software projects on time and within budget.'
        ),
        'resume_filename': 'emily_watson_resume.pdf',
        'original_filename': 'Emily_Watson_Resume_2025.pdf',
        'file_type': 'pdf',
        'skills': [
            ('Agile', 'soft'), ('Scrum', 'soft'),
            ('Kanban', 'soft'), ('Jira', 'tool'),
            ('Confluence', 'tool'), ('Microsoft Project', 'tool'),
            ('Slack', 'tool'), ('Leadership', 'soft'),
            ('Communication', 'soft'), ('Risk Management', 'soft'),
            ('Stakeholder Management', 'soft'),
            ('Budget Management', 'soft'),
            ('Strategic Planning', 'soft'),
            ('English', 'language'), ('Spanish', 'language'),
        ],
        'education': [
            {
                'degree': 'Master of Business Administration',
                'field_of_study': 'Technology Management',
                'institution': 'Northwestern University - Kellogg School',
                'start_year': 2018,
                'end_year': 2020,
                'gpa': 3.85,
            },
            {
                'degree': 'Bachelor of Arts',
                'field_of_study': 'Business Administration',
                'institution': 'University of Illinois at Urbana-Champaign',
                'start_year': 2012,
                'end_year': 2016,
                'gpa': 3.5,
            },
        ],
        'experience': [
            {
                'company': 'Salesforce',
                'title': 'Senior Project Manager',
                'start_date': '2022-04',
                'end_date': None,
                'is_current': True,
                'description': (
                    'Manage a portfolio of 5 concurrent product development '
                    'projects with combined budget of $4M. Lead a team of 25 '
                    'engineers and designers across three time zones.'
                ),
            },
            {
                'company': 'Accenture',
                'title': 'Project Manager',
                'start_date': '2019-01',
                'end_date': '2022-03',
                'is_current': False,
                'description': (
                    'Delivered digital transformation initiatives for Fortune '
                    '500 clients in healthcare and finance. Consistently '
                    'achieved 95%+ on-time delivery rate.'
                ),
            },
            {
                'company': 'ThoughtWorks',
                'title': 'Associate Project Manager',
                'start_date': '2016-07',
                'end_date': '2018-12',
                'is_current': False,
                'description': (
                    'Coordinated agile ceremonies for two scrum teams. Reduced '
                    'sprint cycle defects by 35% through improved backlog '
                    'grooming processes.'
                ),
            },
        ],
    },
    {
        'name': 'Raj Patel',
        'email': 'raj.patel@mlworks.dev',
        'phone': '+1 (206) 555-0189',
        'location': 'Seattle, WA',
        'linkedin_url': 'https://linkedin.com/in/rajpatel-ml',
        'github_url': 'https://github.com/rajpatel-ml',
        'summary': (
            'ML Engineer with 5 years of experience designing and deploying '
            'production machine learning systems at scale. Expertise in deep '
            'learning, MLOps, and real-time inference pipelines.'
        ),
        'resume_filename': 'raj_patel_resume.pdf',
        'original_filename': 'Raj_Patel_Resume.pdf',
        'file_type': 'pdf',
        'skills': [
            ('Python', 'technical'), ('C++', 'technical'),
            ('TensorFlow', 'framework'), ('PyTorch', 'framework'),
            ('Keras', 'framework'), ('Docker', 'tool'),
            ('Kubernetes', 'tool'), ('MLflow', 'tool'),
            ('Apache Spark', 'tool'), ('AWS', 'tool'),
            ('GCP', 'tool'), ('SQL', 'technical'),
            ('Computer Vision', 'technical'), ('NLP', 'technical'),
            ('Analytical Thinking', 'soft'), ('Mentoring', 'soft'),
        ],
        'education': [
            {
                'degree': 'Master of Science',
                'field_of_study': 'Artificial Intelligence',
                'institution': 'Carnegie Mellon University',
                'start_year': 2017,
                'end_year': 2019,
                'gpa': 3.92,
            },
            {
                'degree': 'Bachelor of Technology',
                'field_of_study': 'Computer Science and Engineering',
                'institution': 'Indian Institute of Technology Bombay',
                'start_year': 2013,
                'end_year': 2017,
                'gpa': 3.75,
            },
        ],
        'experience': [
            {
                'company': 'Amazon',
                'title': 'Machine Learning Engineer II',
                'start_date': '2022-05',
                'end_date': None,
                'is_current': True,
                'description': (
                    'Design and deploy real-time recommendation models serving '
                    '200M+ customers. Reduced model inference latency by 60% '
                    'using TensorRT and custom CUDA kernels.'
                ),
            },
            {
                'company': 'Microsoft',
                'title': 'Machine Learning Engineer',
                'start_date': '2019-08',
                'end_date': '2022-04',
                'is_current': False,
                'description': (
                    'Built NLP pipelines for Azure Cognitive Services processing '
                    '1B+ API calls monthly. Developed automated model retraining '
                    'pipelines using MLflow and Kubernetes.'
                ),
            },
            {
                'company': 'NVIDIA',
                'title': 'Deep Learning Intern',
                'start_date': '2018-05',
                'end_date': '2018-08',
                'is_current': False,
                'description': (
                    'Implemented object detection models for autonomous driving '
                    'datasets. Achieved 4% mAP improvement over baseline using '
                    'novel data augmentation techniques.'
                ),
            },
        ],
    },
]


# ---------------------------------------------------------------------------
# Main seeding logic
# ---------------------------------------------------------------------------

def seed():
    """Insert sample candidates, skills, education, experience, and parse logs."""

    print('🗑️  Clearing existing data...')
    ParseLog.query.delete()
    CandidateSkill.query.delete()
    Experience.query.delete()
    Education.query.delete()
    Candidate.query.delete()
    Skill.query.delete()
    db.session.commit()

    now = datetime.now(timezone.utc)

    for idx, data in enumerate(CANDIDATES, start=1):
        print(f'👤 Creating candidate {idx}/5: {data["name"]}')

        candidate = Candidate(
            name=data['name'],
            email=data['email'],
            phone=data['phone'],
            location=data['location'],
            linkedin_url=data.get('linkedin_url'),
            github_url=data.get('github_url'),
            summary=data['summary'],
            resume_filename=data['resume_filename'],
            original_filename=data['original_filename'],
            file_type=data['file_type'],
            raw_text=f"[Sample raw text for {data['name']}]",
            parsed_at=now,
            created_at=now,
        )
        db.session.add(candidate)
        db.session.flush()  # populate candidate.id

        # Skills
        for skill_name, skill_category in data['skills']:
            skill = get_or_create_skill(skill_name, skill_category)
            cs = CandidateSkill(candidate_id=candidate.id, skill_id=skill.id)
            db.session.add(cs)

        # Education
        for edu in data['education']:
            db.session.add(Education(
                candidate_id=candidate.id,
                degree=edu['degree'],
                field_of_study=edu['field_of_study'],
                institution=edu['institution'],
                start_year=edu['start_year'],
                end_year=edu['end_year'],
                gpa=edu['gpa'],
            ))

        # Experience
        for exp in data['experience']:
            db.session.add(Experience(
                candidate_id=candidate.id,
                company=exp['company'],
                title=exp['title'],
                start_date=exp['start_date'],
                end_date=exp['end_date'],
                is_current=exp['is_current'],
                description=exp['description'],
            ))

        # Parse log
        db.session.add(ParseLog(
            candidate_id=candidate.id,
            filename=data['resume_filename'],
            file_type=data['file_type'],
            file_size=len(data['summary'].encode()) * 20,  # approximate
            status='success',
            error_message=None,
            processing_time_ms=120 + idx * 30,
            parsed_at=now,
        ))

    db.session.commit()
    print('✅ Database seeded successfully with 5 candidates!')


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        seed()
