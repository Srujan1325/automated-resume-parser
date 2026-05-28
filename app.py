import os

from flask import Flask, render_template
from flask_cors import CORS

from config import Config
from models import db

# ---------------------------------------------------------------------------
# Application factory (direct creation, no factory function wrapper)
# ---------------------------------------------------------------------------

app = Flask(__name__)
app.config.from_object(Config)

# Initialise extensions
db.init_app(app)
CORS(app)

# Ensure the upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(os.path.join(app.config['BASE_DIR'], 'instance'), exist_ok=True)

# ---------------------------------------------------------------------------
# Register blueprints
# ---------------------------------------------------------------------------
from routes.upload import upload_bp        # noqa: E402
from routes.candidates import candidates_bp  # noqa: E402
from routes.analytics import analytics_bp    # noqa: E402

app.register_blueprint(upload_bp)
app.register_blueprint(candidates_bp)
app.register_blueprint(analytics_bp)

# ---------------------------------------------------------------------------
# Root route – serve the dashboard
# ---------------------------------------------------------------------------

@app.route('/')
def index():
    return render_template('index.html')

# ---------------------------------------------------------------------------
# Create database tables
# ---------------------------------------------------------------------------

with app.app_context():
    db.create_all()

# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

if __name__ == '__main__':
    app.run(port=5002, debug=True)
