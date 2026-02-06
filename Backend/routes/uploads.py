from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
import os
from werkzeug.utils import secure_filename

from ..config import Config

uploads_bp = Blueprint('uploads', __name__)

@uploads_bp.route('/upload/progress', methods=['POST'])
@jwt_required()
def upload_progress():
    """Track upload progress"""
    try:
        # This is a simplified progress tracking
        # In production, use chunked uploads or websockets
        return jsonify({
            'progress': 0,
            'status': 'starting'
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@uploads_bp.route('/upload/check', methods=['POST'])
@jwt_required()
def check_upload():
    """Check if file can be uploaded"""
    try:
        file_size = int(request.headers.get('Content-Length', 0))
        file_type = request.args.get('type', 'book')
        
        if file_type == 'book' and file_size > Config.MAX_BOOK_SIZE:
            return jsonify({
                'allowed': False,
                'error': f'File exceeds {Config.MAX_BOOK_SIZE // (1024*1024)}MB limit'
            }), 400
        
        if file_type == 'cover' and file_size > Config.MAX_COVER_SIZE:
            return jsonify({
                'allowed': False,
                'error': f'File exceeds {Config.MAX_COVER_SIZE // (1024*1024)}MB limit'
            }), 400
        
        return jsonify({'allowed': True}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500