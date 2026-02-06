from flask import request
from sqlalchemy.orm import Query

def paginate_query(query: Query, default_per_page: int = 10):
    """Apply pagination to SQLAlchemy query"""
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', default_per_page))
    
    total = query.count()
    items = query.offset((page - 1) * per_page).limit(per_page).all()
    
    return {
        'items': items,
        'page': page,
        'per_page': per_page,
        'total': total,
        'pages': (total + per_page - 1) // per_page,
        'has_next': (page * per_page) < total,
        'has_prev': page > 1
    }