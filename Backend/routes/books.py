from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime, timedelta
import logging

from ..database import get_db
from ..models.book import Book
from ..models.book_loan import BookLoan
from ..models.book_review import BookReview
from ..models.user import User
from ..models.security_event import SecurityEvent
from ..utils.pagination import paginate_query
from ..utils.security import check_sql_injection, log_attack, log_security_event

books_bp = Blueprint('books', __name__)
logger = logging.getLogger(__name__)

@books_bp.route('/', methods=['GET'])
def get_books():
    """Get books for public/home page with pagination"""
    db = next(get_db())
    
    try:
        genre = request.args.get('genre')
        search = request.args.get('search', '')
        
        # Build query for available books
        query = db.query(Book).filter_by(is_available=True)
        
        if genre:
            query = query.filter_by(genre=genre)
        
        if search:
            query = query.filter(
                (Book.title.ilike(f'%{search}%')) | 
                (Book.author.ilike(f'%{search}%')) |
                (Book.genre.ilike(f'%{search}%'))
            )
        
        # Order by book ID (ascending for pagination)
        query = query.order_by(Book.id.asc())
        
        # Apply pagination
        paginated = paginate_query(query, default_per_page=10)
        
        return jsonify({
            "books": [
                {
                    "id": book.id,
                    "title": book.title,
                    "author": book.author,
                    "description": book.description[:150] + "..." if book.description and len(book.description) > 150 else book.description,
                    "cover_url": book.cover_url,
                    "genre": book.genre,
                    "rating": book.rating,
                    "published_year": book.published_year,
                    "pages": book.pages,
                    "views_count": book.views_count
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

@books_bp.route('/<book_id>', methods=['GET'])
def get_book_details(book_id):
    """Get book details by ID with paginated similar books"""
    db = next(get_db())
    
    try:
        # Get current book
        book = db.query(Book).filter_by(id=book_id, is_available=True).first()
        
        if not book:
            return jsonify({"error": "Book not found"}), 404
        
        # Increment view count
        book.views_count += 1
        
        # Get paginated similar books (same genre, exclude current book)
        page = int(request.args.get('similar_page', 1))
        per_page = int(request.args.get('similar_per_page', 6))
        
        similar_query = db.query(Book).filter(
            Book.genre == book.genre,
            Book.id != book.id,
            Book.is_available == True
        ).order_by(Book.rating.desc(), Book.id.asc())
        
        similar_total = similar_query.count()
        similar_books = similar_query.offset((page - 1) * per_page).limit(per_page).all()
        
        # Get paginated reviews for this book
        reviews_page = int(request.args.get('reviews_page', 1))
        reviews_per_page = int(request.args.get('reviews_per_page', 5))
        
        reviews_query = db.query(BookReview).filter_by(
            book_id=book_id, 
            is_approved=True
        ).join(User).order_by(BookReview.created_at.desc())
        
        reviews_total = reviews_query.count()
        reviews = reviews_query.offset((reviews_page - 1) * reviews_per_page).limit(reviews_per_page).all()
        
        db.commit()
        
        return jsonify({
            "book": {
                "id": book.id,
                "title": book.title,
                "author": book.author,
                "description": book.description,
                "full_description": book.description,
                "cover_url": book.cover_url,
                "genre": book.genre,
                "published_year": book.published_year,
                "pages": book.pages,
                "isbn": book.isbn,
                "language": book.language,
                "rating": book.rating,
                "total_ratings": book.total_ratings,
                "views_count": book.views_count,
                "download_count": book.download_count
            },
            "similar_books": {
                "items": [
                    {
                        "id": b.id,
                        "title": b.title,
                        "author": b.author,
                        "cover_url": b.cover_url,
                        "rating": b.rating,
                        "genre": b.genre,
                        "description": b.description[:100] + "..." if b.description and len(b.description) > 100 else b.description
                    }
                    for b in similar_books
                ],
                "pagination": {
                    "page": page,
                    "per_page": per_page,
                    "total": similar_total,
                    "pages": (similar_total + per_page - 1) // per_page,
                    "has_next": (page * per_page) < similar_total
                }
            },
            "reviews": {
                "items": [
                    {
                        "id": r.id,
                        "user_id": r.user_id,
                        "username": r.user.username if r.user else "Anonymous",
                        "rating": r.rating,
                        "review_text": r.review_text,
                        "created_at": r.created_at.isoformat()
                    }
                    for r in reviews
                ],
                "pagination": {
                    "page": reviews_page,
                    "per_page": reviews_per_page,
                    "total": reviews_total,
                    "pages": (reviews_total + reviews_per_page - 1) // reviews_per_page,
                    "has_next": (reviews_page * reviews_per_page) < reviews_total
                }
            }
        }), 200
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error getting book details: {e}")
        return jsonify({"error": "Failed to get book details"}), 500
    finally:
        db.close()

@books_bp.route('/by-genre/<genre>', methods=['GET'])
def get_books_by_genre(genre):
    """Get books by genre with pagination"""
    db = next(get_db())
    
    try:
        query = db.query(Book).filter_by(
            genre=genre,
            is_available=True
        ).order_by(Book.id.asc())
        
        paginated = paginate_query(query, default_per_page=10)
        
        return jsonify({
            "genre": genre,
            "books": [
                {
                    "id": book.id,
                    "title": book.title,
                    "author": book.author,
                    "description": book.description[:150] + "..." if book.description and len(book.description) > 150 else book.description,
                    "cover_url": book.cover_url,
                    "rating": book.rating,
                    "published_year": book.published_year,
                    "pages": book.pages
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
        logger.error(f"Error getting books by genre: {e}")
        return jsonify({"error": "Failed to get books"}), 500
    finally:
        db.close()