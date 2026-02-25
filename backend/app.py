"""
IntelliDoc - AI-Based Intelligent Document Management System
Main Flask Application Entry Point
"""
import os
import sys
from flask import Flask
from flask_cors import CORS
from models.document import db
import config

# ==========================================================
# CRITICAL WINDOWS DLL FIX FOR PYZBAR (QR DETECTION)
# ==========================================================
if sys.platform == 'win32':
    # 1. Path to DLLs inside your Virtual Environment
    venv_dll_path = os.path.join(os.path.dirname(__file__), 'venv', 'Lib', 'site-packages', 'pyzbar')
    if os.path.exists(venv_dll_path):
        os.add_dll_directory(venv_dll_path)
    
    # 2. Path to DLLs in your project root (if you copied them there)
    root_path = os.path.dirname(os.path.abspath(__file__))
    os.add_dll_directory(root_path)

def create_app():
    """Application factory for creating Flask app"""
    app = Flask(__name__)
    
    # Load configuration
    app.config['SECRET_KEY'] = config.SECRET_KEY
    app.config['SQLALCHEMY_DATABASE_URI'] = config.SQLALCHEMY_DATABASE_URI
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = config.SQLALCHEMY_TRACK_MODIFICATIONS
    app.config['MAX_CONTENT_LENGTH'] = config.MAX_CONTENT_LENGTH
    app.config['UPLOAD_FOLDER'] = config.UPLOAD_FOLDER
    
    # Initialize extensions
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    db.init_app(app)
    
    # Create database tables
    with app.app_context():
        db.create_all()
    
    # Register blueprints
    from routes.upload_routes import upload_bp
    from routes.process_routes import process_bp
    from routes.history_routes import history_bp
    from routes.dashboard_routes import dashboard_bp
    from routes.security_routes import security_bp
    from routes.verification_routes import verification_bp
    from routes.encryption_routes import encryption_bp
    from routes.review_routes import review_bp
    from routes.workflow_routes import workflow_bp
    
    app.register_blueprint(upload_bp, url_prefix='/api')
    app.register_blueprint(process_bp, url_prefix='/api')
    app.register_blueprint(history_bp, url_prefix='/api')
    app.register_blueprint(dashboard_bp, url_prefix='/api')
    app.register_blueprint(security_bp, url_prefix='/api')
    app.register_blueprint(verification_bp, url_prefix='/api')
    app.register_blueprint(encryption_bp, url_prefix='/api/encryption')
    app.register_blueprint(review_bp, url_prefix='/api/review')
    app.register_blueprint(workflow_bp, url_prefix='/api')
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return {'success': False, 'error': 'Resource not found'}, 404
    
    @app.errorhandler(413)
    def file_too_large(error):
        return {'success': False, 'error': 'File too large. Maximum size is 10MB'}, 413
    
    @app.errorhandler(500)
    def internal_error(error):
        return {'success': False, 'error': 'Internal server error'}, 500
    
    # Health check endpoint
    @app.route('/api/health')
    def health_check():
        return {
            'status': 'healthy', 
            'service': 'IntelliDoc API',
            'os': sys.platform
        }
    
    return app


# Create app instance
app = create_app()

if __name__ == '__main__':
    # Standard Debug mode for development
    app.run(debug=True, host='0.0.0.0', port=5000)