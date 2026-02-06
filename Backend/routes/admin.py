from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime, timedelta
import logging

from ..database import get_db
from ..models.user import User
from ..models.role import Role
from ..models.book import Book
from ..models.book_loan import BookLoan
from ..models.librarian_request import LibrarianRequest
from ..models.attack_log import AttackLog
from ..models.security_event import SecurityEvent
from ..models.failed_login_attempt import FailedLoginAttempt
from ..utils.pagination import paginate_query

admin_bp = Blueprint('admin', __name__)
logger = logging.getLogger(__name__)

def require_admin():
    """Check if user is admin"""
    db = next(get_db())
    current_user_id = get_jwt_identity()
    user = db.query(User).filter_by(id=current_user_id).first()
    
    if not user or user.role.name != 'admin':
        db.close()
        return False, jsonify({"error": "Admin access required"}), 403
    
    return True, user, db

@admin_bp.route('/dashboard', methods=['GET'])
@jwt_required()
def admin_dashboard():
    """Get admin dashboard statistics (limited data)"""
    is_admin, response, db = require_admin()
    if not is_admin:
        return response
    
    try:
        # Get limited stats (first 10 entries for each)
        total_books = db.query(Book).count()
        total_users = db.query(User).filter_by(role_id=db.query(Role).filter_by(name='user').first().id).count()
        total_librarians = db.query(User).filter_by(role_id=db.query(Role).filter_by(name='librarian').first().id).count()
        
        # Get recent books (first 10)
        recent_books = db.query(Book).order_by(Book.created_at.desc()).limit(10).all()
        
        # Get recent users (first 10)
        recent_users = db.query(User).order_by(User.created_at.desc()).limit(10).all()
        
        # Get pending requests (first 10)
        pending_requests = db.query(LibrarianRequest).filter_by(status='pending').limit(10).all()
        
        # Get recent security events (first 10)
        recent_security_events = db.query(SecurityEvent).order_by(
            SecurityEvent.created_at.desc()
        ).limit(10).all()
        
        # Get recent failed login attempts (first 10)
        recent_failed_logins = db.query(FailedLoginAttempt).order_by(
            FailedLoginAttempt.created_at.desc()
        ).limit(10).all()
        
        # Calculate 24h stats
        last_24h = datetime.utcnow() - timedelta(hours=24)
        new_users_24h = db.query(User).filter(User.created_at >= last_24h).count()
        new_books_24h = db.query(Book).filter(Book.created_at >= last_24h).count()
        attacks_24h = db.query(AttackLog).filter(AttackLog.created_at >= last_24h).count()
        
        return jsonify({
            "stats": {
                "totalBooks": total_books,
                "totalUsers": total_users,
                "totalLibrarians": total_librarians,
                "newUsers24h": new_users_24h,
                "newBooks24h": new_books_24h,
                "attacks24h": attacks_24h
            },
            "recent_data": {
                "books": [
                    {
                        "id": book.id,
                        "title": book.title,
                        "author": book.author,
                        "added_at": book.created_at.isoformat()
                    }
                    for book in recent_books
                ],
                "users": [
                    {
                        "id": user.id,
                        "username": user.username,
                        "email": user.email,
                        "role": user.role.name,
                        "joined_at": user.created_at.isoformat()
                    }
                    for user in recent_users
                ],
                "pending_requests": [
                    {
                        "id": req.id,
                        "user_id": req.user_id,
                        "user_name": req.user.username if req.user else "Unknown",
                        "requested_at": req.created_at.isoformat()
                    }
                    for req in pending_requests
                ]
            },
            "security": {
                "recent_events": [
                    {
                        "id": event.id,
                        "event_type": event.event_type,
                        "description": event.description,
                        "severity": event.severity,
                        "timestamp": event.created_at.isoformat()
                    }
                    for event in recent_security_events
                ],
                "recent_failed_logins": [
                    {
                        "id": attempt.id,
                        "ip_address": attempt.ip_address,
                        "username": attempt.username,
                        "reason": attempt.reason,
                        "timestamp": attempt.created_at.isoformat()
                    }
                    for attempt in recent_failed_logins
                ]
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting admin dashboard: {e}")
        return jsonify({"error": "Failed to get dashboard data"}), 500
    finally:
        db.close()

@admin_bp.route('/users', methods=['GET'])
@jwt_required()
def get_all_users():
    """Get all users with pagination"""
    is_admin, response, db = require_admin()
    if not is_admin:
        return response
    
    try:
        # Get users with their role, ordered by ID
        query = db.query(User).join(Role).order_by(User.id.asc())
        
        # Apply pagination
        paginated = paginate_query(query, default_per_page=10)
        
        return jsonify({
            "users": [
                {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                    "mobile_no": user.mobile_no,
                    "role": user.role.name,
                    "is_verified": user.is_verified,
                    "is_active": user.is_active,
                    "created_at": user.created_at.isoformat(),
                    "last_login": user.last_login.isoformat() if user.last_login else None
                }
                for user in paginated['items']
            ],
            "pagination": {
                "page": paginated['page'],
                "per_page": paginated['per_page'],
                "total": paginated['total'],
                "pages": paginated['pages'],
                "has_next": paginated['has_next'],
                "has_prev": paginated['has_prev']
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting users: {e}")
        return jsonify({"error": "Failed to get users"}), 500
    finally:
        db.close()

@admin_bp.route('/books', methods=['GET'])
@jwt_required()
def get_all_books():
    """Get all books with pagination"""
    is_admin, response, db = require_admin()
    if not is_admin:
        return response
    
    try:
        search = request.args.get('search', '')
        
        # Build query
        query = db.query(Book).order_by(Book.id.asc())
        
        if search:
            query = query.filter(
                (Book.title.ilike(f'%{search}%')) | 
                (Book.author.ilike(f'%{search}%'))
            )
        
        # Apply pagination
        paginated = paginate_query(query, default_per_page=10)
        
        return jsonify({
            "books": [
                {
                    "id": book.id,
                    "title": book.title,
                    "author": book.author,
                    "genre": book.genre,
                    "isbn": book.isbn,
                    "published_year": book.published_year,
                    "pages": book.pages,
                    "rating": book.rating,
                    "views_count": book.views_count,
                    "download_count": book.download_count,
                    "is_available": book.is_available,
                    "added_by": book.added_by,
                    "added_at": book.created_at.isoformat()
                }
                for book in paginated['items']
            ],
            "pagination": {
                "page": paginated['page'],
                "per_page": paginated['per_page'],
                "total": paginated['total'],
                "pages": paginated['pages'],
                "has_next": paginated['has_next'],
                "has_prev": paginated['has_prev']
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting books: {e}")
        return jsonify({"error": "Failed to get books"}), 500
    finally:
        db.close()

@admin_bp.route('/security/attack-logs', methods=['GET'])
@jwt_required()
def get_attack_logs():
    """Get attack logs with pagination"""
    is_admin, response, db = require_admin()
    if not is_admin:
        return response
    
    try:
        attack_type = request.args.get('type')
        severity = request.args.get('severity')
        
        # Build query
        query = db.query(AttackLog).order_by(AttackLog.id.asc())
        
        if attack_type:
            query = query.filter_by(attack_type=attack_type)
        if severity:
            query = query.filter_by(severity=severity)
        
        # Apply pagination
        paginated = paginate_query(query, default_per_page=10)
        
        return jsonify({
            "attack_logs": [
                {
                    "id": log.id,
                    "attack_type": log.attack_type,
                    "ip_address": log.ip_address,
                    "timestamp": log.created_at.isoformat(),
                    "severity": log.severity,
                    "is_blocked": log.is_blocked,
                    "request_method": log.request_method,
                    "request_path": log.request_path,
                    "detected_by": log.detected_by
                }
                for log in paginated['items']
            ],
            "pagination": {
                "page": paginated['page'],
                "per_page": paginated['per_page'],
                "total": paginated['total'],
                "pages": paginated['pages'],
                "has_next": paginated['has_next'],
                "has_prev": paginated['has_prev']
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting attack logs: {e}")
        return jsonify({"error": "Failed to get attack logs"}), 500
    finally:
        db.close()