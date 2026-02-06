from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
import logging

from ..database import get_db
from ..models.user import User
from ..models.book import Book
from ..models.role import Role
from ..models.security_event import SecurityEvent
from ..utils.pagination import paginate_query
from ..utils.security import check_sql_injection

librarian_bp = Blueprint('librarian', __name__)
logger = logging.getLogger(__name__)

def require_librarian():
    """Check if user is librarian or admin"""
    db = next(get_db())
    current_user_id = get_jwt_identity()
    user = db.query(User).filter_by(id=current_user_id).first()
    
    if not user or user.role.name not in ['librarian', 'admin']:
        db.close()
        return False, jsonify({"error": "Librarian access required"}), 403
    
    return True, user, db

@librarian_bp.route('/dashboard', methods=['GET'])
@jwt_required()
def librarian_dashboard():
    """Get librarian dashboard with limited data"""
    is_librarian, response, db = require_librarian()
    if not is_librarian:
        return response
    
    try:
        current_user_id = get_jwt_identity()
        
        # Get librarian's stats
        total_books = db.query(Book).count()
        books_added_by_me = db.query(Book).filter_by(added_by=current_user_id).count()
        
        # Get recent books added by this librarian (first 10)
        my_recent_books = db.query(Book).filter_by(added_by=current_user_id)\
                          .order_by(Book.created_at.desc())\
                          .limit(10)\
                          .all()
        
        # Get all recent books (first 10)
        recent_books = db.query(Book).order_by(Book.created_at.desc())\
                        .limit(10)\
                        .all()
        
        return jsonify({
            "stats": {
                "totalBooks": total_books,
                "booksAddedByMe": books_added_by_me
            },
            "my_recent_books": [
                {
                    "id": book.id,
                    "title": book.title,
                    "author": book.author,
                    "genre": book.genre,
                    "added_at": book.created_at.isoformat(),
                    "cover_url": book.cover_url,
                    "is_available": book.is_available
                }
                for book in my_recent_books
            ],
            "recent_books": [
                {
                    "id": book.id,
                    "title": book.title,
                    "author": book.author,
                    "genre": book.genre,
                    "added_at": book.created_at.isoformat(),
                    "added_by": book.added_by,
                    "cover_url": book.cover_url
                }
                for book in recent_books
            ]
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting librarian dashboard: {e}")
        return jsonify({"error": "Failed to get dashboard data"}), 500
    finally:
        db.close()

@librarian_bp.route('/books', methods=['GET'])
@jwt_required()
def get_books():
    """Get all books for librarian management with pagination"""
    is_librarian, response, db = require_librarian()
    if not is_librarian:
        return response
    
    try:
        search = request.args.get('search', '')
        
        # Build query
        query = db.query(Book).order_by(Book.id.asc())
        
        if search:
            query = query.filter(
                (Book.title.ilike(f'%{search}%')) | 
                (Book.author.ilike(f'%{search}%')) |
                (Book.genre.ilike(f'%{search}%'))
            )
        
        # Apply pagination
        paginated = paginate_query(query, default_per_page=10)
        
        return jsonify({
            "books": [
                {
                    "id": book.id,
                    "title": book.title,
                    "author": book.author,
                    "description": book.description,
                    "cover_url": book.cover_url,
                    "genre": book.genre,
                    "published_year": book.published_year,
                    "pages": book.pages,
                    "isbn": book.isbn,
                    "language": book.language,
                    "rating": book.rating,
                    "views_count": book.views_count,
                    "download_count": book.download_count,
                    "is_available": book.is_available,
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