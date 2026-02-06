from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from datetime import timedelta, datetime
from routes.auth import get_db
import logging
import os

# Import models to ensure they're registered with SQLAlchemy
from models.base import Base
from models.user import User
from models.role import Role
from models.book import Book
from models.book_loan import BookLoan
from models.book_review import BookReview
from models.category import Category
from models.payment import Payment
from models.notification import Notification
from models.user_session import UserSession
from models.failed_login_attempt import FailedLoginAttempt
from models.attack_log import AttackLog
from models.ip_blacklist import IPBlacklist
from models.security_event import SecurityEvent    
from models.sql_injection_attempt import SQLInjectionAttempt
from models.librarian_request import LibrarianRequest

# Import database and config - FIXED: Use Config class from config.py
from database import engine, SessionLocal
from config import Config  # Keep original import - works with config.py wrapper

# Import ALL routes
from routes.auth import auth_bp
from routes.uploads import uploads_bp
from routes.books import books_bp
from routes.users import users_bp
from routes.admin import admin_bp
from routes.librarian import librarian_bp
from utils.security import security_bp

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def create_app():
    """Create and configure the Flask application"""
    app = Flask(__name__)
    
    # Load configuration - FIXED: works with Config wrapper class
    app.config.from_object(Config)
    
    # JWT Configuration
    app.config['JWT_SECRET_KEY'] = Config.SECRET_KEY
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)
    app.config['JWT_TOKEN_LOCATION'] = ['headers', 'cookies']
    
    # CORS Configuration
    CORS(app, 
         origins=Config.CORS_ORIGINS, 
         supports_credentials=True,
         allow_headers=["Content-Type", "Authorization"],
         methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"]
    )
    
    # Initialize JWT
    jwt = JWTManager(app)
    
    # Create uploads directory if it doesn't exist
    if not os.path.exists(Config.UPLOAD_FOLDER):
        os.makedirs(Config.UPLOAD_FOLDER)
    
    # Create database tables
    logger.info("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created successfully")
    
    # Create default data
    create_default_data(app)
    
    # Register ALL blueprints (routes)
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(uploads_bp, url_prefix='/api/uploads')
    app.register_blueprint(books_bp, url_prefix='/api/books')
    app.register_blueprint(users_bp, url_prefix='/api/users')
    app.register_blueprint(admin_bp, url_prefix='/api/admin')
    app.register_blueprint(librarian_bp, url_prefix='/api/librarian')
    app.register_blueprint(security_bp, url_prefix='/api/security')
    
    # Request middleware for security logging
    @app.before_request
    def before_request():
        # Skip logging for health check
        if request.path == '/health':
            return
        
        # Log all requests to security events for monitoring
        try:
            db = SessionLocal()
            security_event = SecurityEvent(
                event_type="http_request",
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent', ''),
                description=f"{request.method} {request.path}",
                severity="info",
                meta_data={
                    "method": request.method,
                    "path": request.path,
                    "query_params": dict(request.args),
                    "content_type": request.content_type
                }
            )
            db.add(security_event)
            db.commit()
        except Exception as e:
            logger.error(f"Error logging request: {e}")
        finally:
            db.close()
    
    # Basic routes
    @app.route('/')
    def index():
        return jsonify({
            "app": "eBookHub",
            "version": "1.0.0",
            "description": "Digital Library Management System",
            "author": "Your Team",
            "endpoints": {
                "authentication": "/api/auth",
                "uploads": "/api/uploads",
                "books": "/api/books",
                "users": "/api/users",
                "admin": "/api/admin",
                "librarian": "/api/librarian",
                "security": "/api/security"
            }
        })
    
    @app.route('/health')
    def health_check():
        """Health check endpoint"""
        try:
            # Test database connection
            db = SessionLocal()
            db.execute("SELECT 1")
            db.close()
            
            return jsonify({
                "status": "healthy",
                "database": "connected",
                "timestamp": datetime.utcnow().isoformat()
            })
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return jsonify({
                "status": "unhealthy",
                "database": "disconnected",
                "error": str(e)
            }), 500
    
    @app.route('/api')
    def api_info():
        """API information endpoint"""
        return jsonify({
            "name": "eBookHub API",
            "version": "1.0.0",
            "documentation": "Coming soon...",
            "models": [
                "User", "Role", "Book", "BookLoan", "BookReview",
                "Category", "Payment", "Notification", "UserSession",
                "FailedLoginAttempt", "AttackLog", "IPBlacklist",
                "SecurityEvent", "SQLInjectionAttempt", "LibrarianRequest"
            ]
        })
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            "error": "Not Found",
            "message": "The requested resource was not found",
            "path": request.path
        }), 404
    
    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({
            "error": "Bad Request",
            "message": str(error.description) if hasattr(error, 'description') else "Invalid request"
        }), 400
    
    @app.errorhandler(401)
    def unauthorized(error):
        return jsonify({
            "error": "Unauthorized",
            "message": "Authentication required"
        }), 401
    
    @app.errorhandler(403)
    def forbidden(error):
        return jsonify({
            "error": "Forbidden",
            "message": "You don't have permission to access this resource"
        }), 403
    
    @app.errorhandler(500)
    def internal_error(error):
        logger.error(f"Internal server error: {error}")
        return jsonify({
            "error": "Internal Server Error",
            "message": "Something went wrong on our end"
        }), 500
    
    return app

def create_default_data(app):
    """Create default roles and admin user"""
    with app.app_context():
        db = SessionLocal()
        try:
            # Create default roles if they don't exist
            roles_data = [
                {
                    "name": "admin",
                    "description": "System administrator with full access",
                    "permissions": {
                        "can_manage_users": True,
                        "can_manage_books": True,
                        "can_manage_categories": True,
                        "can_view_reports": True,
                        "can_manage_settings": True,
                        "can_view_dashboard": True
                    }
                },
                {
                    "name": "librarian",
                    "description": "Librarian with book management access",
                    "permissions": {
                        "can_manage_books": True,
                        "can_manage_categories": True,
                        "can_view_reports": True,
                        "can_view_dashboard": True,
                        "can_manage_users": False,
                        "can_manage_settings": False
                    }
                },
                {
                    "name": "user",
                    "description": "Regular user with basic access",
                    "permissions": {
                        "can_view_books": True,
                        "can_borrow_books": True,
                        "can_review_books": True,
                        "can_view_dashboard": True,
                        "can_manage_books": False,
                        "can_manage_users": False
                    }
                }
            ]
            
            for role_info in roles_data:
                existing_role = db.query(Role).filter_by(name=role_info["name"]).first()
                if not existing_role:
                    role = Role(
                        name=role_info["name"],
                        description=role_info["description"],
                        permissions=role_info["permissions"]
                    )
                    db.add(role)
                    logger.info(f"Created role: {role_info['name']}")
            
            db.commit()
            logger.info("Default roles created successfully")
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error creating default data: {e}")
        finally:
            db.close()

# Create the Flask application instance
app = create_app()

if __name__ == '__main__':
    logger.info("Starting eBookHub server...")
    logger.info(f"Database URL: {Config.DATABASE_URL}")
    logger.info(f"Upload folder: {Config.UPLOAD_FOLDER}")
    logger.info(f"CORS origins: {Config.CORS_ORIGINS}")
    
    app.run(
        host='0.0.0.0',
        port=3000,
        debug=True,
        threaded=True
    )
