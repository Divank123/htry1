from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
import logging

from ..database import get_db
from ..models.user import User
from ..models.book import Book
from ..models.book_loan import BookLoan
from ..models.book_review import BookReview
from ..models.security_event import SecurityEvent

users_bp = Blueprint('users', __name__)
logger = logging.getLogger(__name__)

@users_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_user_profile():
    """Get current user profile"""
    db = next(get_db())
    
    try:
        current_user_id = get_jwt_identity()
        user = db.query(User).filter_by(id=current_user_id).first()
        
        if not user:
            return jsonify({"error": "User not found"}), 404
        
        # Get user's active loans
        active_loans = db.query(BookLoan).filter_by(
            user_id=current_user_id,
            is_returned=False
        ).count()
        
        # Get user's reviews count
        reviews_count = db.query(BookReview).filter_by(user_id=current_user_id).count()
        
        return jsonify({
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "mobile_no": user.mobile_no,
                "role": user.role.name,
                "is_verified": user.is_verified,
                "created_at": user.created_at.isoformat(),
                "last_login": user.last_login.isoformat() if user.last_login else None
            },
            "stats": {
                "active_loans": active_loans,
                "total_reviews": reviews_count
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting user profile: {e}")
        return jsonify({"error": "Failed to get profile"}), 500
    finally:
        db.close()

@users_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_user_profile():
    """Update user profile"""
    db = next(get_db())
    
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()
        
        user = db.query(User).filter_by(id=current_user_id).first()
        if not user:
            return jsonify({"error": "User not found"}), 404
        
        # Update allowed fields
        if 'username' in data:
            # Check if username is already taken
            existing_user = db.query(User).filter(
                User.username == data['username'],
                User.id != current_user_id
            ).first()
            if existing_user:
                return jsonify({"error": "Username already taken"}), 400
            user.username = data['username']
        
        if 'mobile_no' in data:
            user.mobile_no = data['mobile_no']
        
        # Log security event
        security_event = SecurityEvent(
            event_type="profile_updated",
            user_id=current_user_id,
            ip_address=request.remote_addr,
            description="User profile updated",
            severity="info"
        )
        db.add(security_event)
        
        db.commit()
        
        return jsonify({
            "message": "Profile updated successfully",
            "user": {
                "username": user.username,
                "email": user.email,
                "mobile_no": user.mobile_no
            }
        }), 200
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating profile: {e}")
        return jsonify({"error": "Failed to update profile"}), 500
    finally:
        db.close()

@users_bp.route('/loans', methods=['GET'])
@jwt_required()
def get_user_loans():
    """Get current user's book loans"""
    db = next(get_db())
    
    try:
        current_user_id = get_jwt_identity()
        
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 10))
        status = request.args.get('status')  # 'active' or 'returned'
        
        # Build query
        query = db.query(BookLoan).filter_by(user_id=current_user_id)
        
        if status == 'active':
            query = query.filter_by(is_returned=False)
        elif status == 'returned':
            query = query.filter_by(is_returned=True)
        
        # Get total count
        total = query.count()
        
        # Get paginated results with book details
        loans = query.join(Book, BookLoan.book_id == Book.id)\
                    .order_by(BookLoan.loan_date.desc())\
                    .offset((page - 1) * per_page)\
                    .limit(per_page)\
                    .all()
        
        return jsonify({
            "page": page,
            "per_page": per_page,
            "total": total,
            "loans": [
                {
                    "id": loan.id,
                    "book_id": loan.book_id,
                    "book_title": loan.book.title,
                    "book_author": loan.book.author,
                    "book_cover_url": loan.book.cover_url,
                    "loan_type": loan.loan_type,
                    "loan_date": loan.loan_date.isoformat(),
                    "due_date": loan.due_date.isoformat() if loan.due_date else None,
                    "return_date": loan.return_date.isoformat() if loan.return_date else None,
                    "is_returned": loan.is_returned
                }
                for loan in loans
            ]
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting user loans: {e}")
        return jsonify({"error": "Failed to get loans"}), 500
    finally:
        db.close()

@users_bp.route('/reviews', methods=['GET'])
@jwt_required()
def get_user_reviews():
    """Get current user's book reviews"""
    db = next(get_db())
    
    try:
        current_user_id = get_jwt_identity()
        
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 10))
        
        # Build query
        query = db.query(BookReview).filter_by(user_id=current_user_id)
        
        # Get total count
        total = query.count()
        
        # Get paginated results with book details
        reviews = query.join(Book, BookReview.book_id == Book.id)\
                      .order_by(BookReview.created_at.desc())\
                      .offset((page - 1) * per_page)\
                      .limit(per_page)\
                      .all()
        
        return jsonify({
            "page": page,
            "per_page": per_page,
            "total": total,
            "reviews": [
                {
                    "id": review.id,
                    "book_id": review.book_id,
                    "book_title": review.book.title,
                    "book_author": review.book.author,
                    "book_cover_url": review.book.cover_url,
                    "rating": review.rating,
                    "review_text": review.review_text,
                    "is_approved": review.is_approved,
                    "created_at": review.created_at.isoformat()
                }
                for review in reviews
            ]
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting user reviews: {e}")
        return jsonify({"error": "Failed to get reviews"}), 500
    finally:
        db.close()