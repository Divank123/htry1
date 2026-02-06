from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from datetime import datetime, timedelta
import bcrypt
import logging

from ..database import get_db
from ..models.user import User
from ..models.role import Role
from ..models.failed_login_attempt import FailedLoginAttempt
from ..models.user_session import UserSession
from ..models.security_event import SecurityEvent
from ..models.attack_log import AttackLog
from ..utils.security import check_sql_injection

auth_bp = Blueprint('auth', __name__)
logger = logging.getLogger(__name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    """User registration endpoint"""
    db = next(get_db())
    
    try:
        data = request.get_json()
        
        # Validation
        if not data.get('email') or not data.get('password'):
            return jsonify({"error": "Email and password are required"}), 400
        
        # Check honeypot fields
        honeypot_fields = ['confirm_email', 'website', 'phone_number']
        for field in honeypot_fields:
            if field in data and data[field]:
                # Log bot attempt
                attack_log = AttackLog(
                    attack_type="honeypot_trap",
                    ip_address=request.remote_addr,
                    user_agent=request.headers.get('User-Agent'),
                    request_method=request.method,
                    request_path=request.path,
                    payload=str(data),
                    severity="low",
                    is_blocked=True,
                    site_identifier="ebookhub",
                    detected_by="honeypot"
                )
                db.add(attack_log)
                db.commit()
                return jsonify({"error": "Registration failed"}), 400
        
        # Check SQL injection
        for key, value in data.items():
            if isinstance(value, str) and check_sql_injection(value):
                attack_log = AttackLog(
                    attack_type="sql_injection",
                    ip_address=request.remote_addr,
                    user_agent=request.headers.get('User-Agent'),
                    request_method=request.method,
                    request_path=request.path,
                    payload=f"{key}={value}",
                    severity="high",
                    is_blocked=True,
                    site_identifier="ebookhub",
                    detected_by="sql_injection_detector"
                )
                db.add(attack_log)
                db.commit()
                return jsonify({"error": "Invalid input detected"}), 400
        
        # Check existing user
        existing_user = db.query(User).filter(
            (User.email == data['email']) | 
            (User.username == data.get('username', ''))
        ).first()
        
        if existing_user:
            return jsonify({"error": "User already exists"}), 400
        
        # Hash password
        hashed_password = bcrypt.hashpw(
            data['password'].encode('utf-8'), 
            bcrypt.gensalt()
        ).decode('utf-8')
        
        # Get role
        role_name = data.get('role', 'user')
        role = db.query(Role).filter(Role.name == role_name).first()
        if not role:
            role = db.query(Role).filter(Role.name == 'user').first()
        
        # Create user
        user = User(
            username=data.get('username', data['email'].split('@')[0]),
            email=data['email'],
            mobile_no=data.get('mobile'),
            password_hash=hashed_password,
            role_id=role.id
        )
        
        db.add(user)
        
        # Log security event
        security_event = SecurityEvent(
            event_type="user_registered",
            user_id=user.id,
            ip_address=request.remote_addr,
            description=f"User {user.username} registered",
            severity="info"
        )
        db.add(security_event)
        
        db.commit()
        
        return jsonify({
            "message": "Registration successful",
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "role": role.name
            }
        }), 201
        
    except Exception as e:
        db.rollback()
        logger.error(f"Registration error: {e}")
        return jsonify({"error": "Registration failed"}), 500
    finally:
        db.close()

@auth_bp.route('/login', methods=['POST'])
def login():
    """User login endpoint"""
    db = next(get_db())
    
    try:
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        
        if not email or not password:
            return jsonify({"error": "Email and password are required"}), 400
        
        # Check SQL injection
        if check_sql_injection(email) or check_sql_injection(password):
            attack_log = AttackLog(
                attack_type="sql_injection",
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent'),
                request_method=request.method,
                request_path=request.path,
                payload=f"email={email}",
                severity="high",
                is_blocked=True,
                site_identifier="ebookhub",
                detected_by="login_endpoint"
            )
            db.add(attack_log)
            db.commit()
            return jsonify({"error": "Invalid credentials"}), 401
        
        # Find user
        user = db.query(User).filter(User.email == email).first()
        
        # Log login attempt
        failed_attempt = FailedLoginAttempt(
            ip_address=request.remote_addr,
            username=email,
            attempted_password=password[:50] if password else "",
            user_agent=request.headers.get('User-Agent'),
            reason="invalid_credentials" if not user else "attempt",
            site_identifier="ebookhub"
        )
        db.add(failed_attempt)
        
        # Check if user exists and password is correct
        if not user or not bcrypt.checkpw(password.encode('utf-8'), user.password_hash.encode('utf-8')):
            # Update failed attempts
            if user:
                user.failed_login_attempts += 1
                if user.failed_login_attempts >= 5:  # Lock after 5 attempts
                    user.account_locked_until = datetime.utcnow() + timedelta(minutes=15)
                    security_event = SecurityEvent(
                        event_type="account_locked",
                        user_id=user.id,
                        ip_address=request.remote_addr,
                        description="Account locked due to failed attempts",
                        severity="warning"
                    )
                    db.add(security_event)
            
            db.commit()
            return jsonify({"error": "Invalid credentials"}), 401
        
        # Reset failed attempts on successful login
        user.failed_login_attempts = 0
        user.account_locked_until = None
        user.last_login = datetime.utcnow()
        
        # Create access token
        access_token = create_access_token(
            identity=user.id,
            expires_delta=timedelta(hours=24)
        )
        
        # Create session
        session = UserSession(
            user_id=user.id,
            session_token=access_token,
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent'),
            expires_at=datetime.utcnow() + timedelta(hours=24)
        )
        
        # Log successful login
        security_event = SecurityEvent(
            event_type="login_success",
            user_id=user.id,
            ip_address=request.remote_addr,
            description=f"User {user.username} logged in",
            severity="info"
        )
        
        db.add(session)
        db.add(security_event)
        db.commit()
        
        return jsonify({
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "role": user.role.name,
                "is_verified": user.is_verified
            }
        }), 200
        
    except Exception as e:
        db.rollback()
        logger.error(f"Login error: {e}")
        return jsonify({"error": "Login failed"}), 500
    finally:
        db.close()

@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """User logout endpoint"""
    db = next(get_db())
    
    try:
        current_user_id = get_jwt_identity()
        
        # Invalidate session
        session = db.query(UserSession).filter(
            UserSession.user_id == current_user_id,
            UserSession.is_active == True
        ).first()
        
        if session:
            session.is_active = False
            session.last_activity = datetime.utcnow()
            
            security_event = SecurityEvent(
                event_type="logout",
                user_id=current_user_id,
                ip_address=request.remote_addr,
                description="User logged out",
                severity="info"
            )
            db.add(security_event)
            db.commit()
        
        return jsonify({"message": "Logged out successfully"}), 200
        
    except Exception as e:
        db.rollback()
        logger.error(f"Logout error: {e}")
        return jsonify({"error": "Logout failed"}), 500
    finally:
        db.close()