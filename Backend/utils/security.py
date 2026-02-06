import re
import logging
from datetime import datetime
from functools import wraps
from flask import request, jsonify
from ..models.attack_log import AttackLog
from ..models.sql_injection_attempt import SQLInjectionAttempt
from ..models.security_event import SecurityEvent
from ..database import get_db

logger = logging.getLogger(__name__)

# SQL Injection patterns
SQL_PATTERNS = [
    r"(\%27)|(\')|(\-\-)|(\%23)|(#)",
    r"((\%3D)|(=))[^\n]*((\%27)|(\')|(\-\-)|(\%3B)|(;))",
    r"\w*((\%27)|(\'))((\%6F)|o|(\%4F))((\%72)|r|(\%52))",
    r"((\%27)|(\'))union",
    r"exec(\s|\+)+(s|x)p\w+",
]

def check_sql_injection(input_string):
    """Check if input contains SQL injection patterns"""
    if not isinstance(input_string, str):
        return False
    
    for pattern in SQL_PATTERNS:
        if re.search(pattern, input_string, re.IGNORECASE):
            logger.warning(f"SQL injection detected: {input_string[:50]}")
            return True
    return False

def log_sql_injection_attempt(input_string, param_name=None):
    """Log SQL injection attempt to database"""
    db = next(get_db())
    try:
        sql_attempt = SQLInjectionAttempt(
            ip_address=request.remote_addr,
            attempted_query=input_string[:500],
            vulnerable_parameter=param_name,
            detected_pattern="sql_injection",
            payload=input_string[:500],
            site_identifier="ebookhub",
            is_successful=False
        )
        db.add(sql_attempt)
        db.commit()
    except Exception as e:
        logger.error(f"Error logging SQL injection attempt: {e}")
    finally:
        db.close()

def log_attack(attack_type, payload=None, severity="medium", is_blocked=True):
    """Log attack attempt to database"""
    db = next(get_db())
    try:
        attack_log = AttackLog(
            attack_type=attack_type,
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent', ''),
            request_method=request.method,
            request_path=request.path,
            request_params=dict(request.args),
            request_body=request.get_data(as_text=True)[:1000] if request.data else None,
            payload=payload[:500] if payload else None,
            severity=severity,
            is_blocked=is_blocked,
            site_identifier="ebookhub",
            detected_by="security_middleware"
        )
        db.add(attack_log)
        db.commit()
    except Exception as e:
        logger.error(f"Error logging attack: {e}")
    finally:
        db.close()

def log_security_event(event_type, user_id=None, description="", severity="info", meta_data=None):
    """Log security event to database"""
    db = next(get_db())
    try:
        event = SecurityEvent(
            event_type=event_type,
            user_id=user_id,
            ip_address=request.remote_addr,
            description=description,
            meta_data=meta_data or {},
            severity=severity
        )
        db.add(event)
        db.commit()
    except Exception as e:
        logger.error(f"Error logging security event: {e}")
    finally:
        db.close()

def check_honeypot_fields(data):
    """Check for honeypot fields in form data"""
    honeypot_fields = ['confirm_email', 'website', 'phone_number', 'subject', 'url']
    
    for field in honeypot_fields:
        if field in data and data[field]:
            logger.warning(f"Honeypot field detected: {field}")
            return True, field
    
    return False, None

def security_middleware(func):
    """Decorator for security checks on endpoints"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        # Check for SQL injection in query parameters
        for param, value in request.args.items():
            if isinstance(value, str) and check_sql_injection(value):
                log_sql_injection_attempt(value, param)
                log_attack("sql_injection", f"{param}={value}", "high")
                return jsonify({"error": "Invalid request"}), 400
        
        # Check for SQL injection in form data
        if request.method in ['POST', 'PUT']:
            try:
                form_data = request.get_json() or request.form
                for key, value in form_data.items():
                    if isinstance(value, str) and check_sql_injection(value):
                        log_sql_injection_attempt(value, key)
                        log_attack("sql_injection", f"{key}={value}", "high")
                        return jsonify({"error": "Invalid input"}), 400
                
                # Check honeypot fields
                is_bot, honeypot_field = check_honeypot_fields(form_data)
                if is_bot:
                    log_attack("honeypot_trap", f"Honeypot field: {honeypot_field}", "low")
                    return jsonify({"error": "Invalid request"}), 400
            except:
                pass
        
        return func(*args, **kwargs)
    
    return wrapper


# Expose a small Blueprint for security endpoints so app can register it
from flask import Blueprint

security_bp = Blueprint('security', __name__)


@security_bp.route('/events', methods=['GET'])
def list_security_events():
    try:
        db = next(get_db())
        events = db.query(SecurityEvent).order_by(SecurityEvent.id.desc()).limit(50).all()
        result = [
            {
                'id': e.id,
                'event_type': e.event_type,
                'ip_address': e.ip_address,
                'description': e.description,
                'severity': e.severity,
                'timestamp': e.timestamp.isoformat() if hasattr(e, 'timestamp') else None
            }
            for e in events
        ]
        return jsonify(result), 200
    except Exception as ex:
        logger.error(f"Error fetching security events: {ex}")
        return jsonify({'error': 'Unable to fetch events'}), 500