"""SQLAlchemy models for the project.

This file defines the `db` instance and all tables used by the current app.
"""

from __future__ import annotations

from datetime import datetime

from flask_sqlalchemy import SQLAlchemy


db = SQLAlchemy()

try:
    from sqlalchemy.dialects.postgresql import JSON as JSONTYPE  # type: ignore
except Exception:
    JSONTYPE = None


def _json_col():
    return JSONTYPE if JSONTYPE else db.Text


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    phone = db.Column(db.String(20), unique=True, nullable=False)
    unit = db.Column(db.String(50), nullable=False)
    resident_type = db.Column(db.String(50), default='resident')

    # Backward compatible latest embedding storage
    face_embedding = db.Column(db.Text)

    id_number = db.Column(db.String(50), unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

    credentials = db.relationship('Credential', backref='user', lazy=True, cascade='all, delete-orphan')
    access_logs = db.relationship('AccessLog', backref='user', lazy=True)
    embeddings = db.relationship('FaceEmbedding', backref='user', lazy=True, cascade='all, delete-orphan')
    audit_logs = db.relationship('AuditLog', backref='user', lazy=True)
    anomaly_logs = db.relationship('AnomalyLog', backref='user', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'phone': self.phone,
            'unit': self.unit,
            'resident_type': self.resident_type,
            'id_number': self.id_number,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'is_active': self.is_active,
        }


class FaceEmbedding(db.Model):
    __tablename__ = 'face_embeddings'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    embedding = db.Column(db.Text, nullable=False)  # JSON list (512 floats)
    model_name = db.Column(db.String(64), default='Facenet512')
    detector_backend = db.Column(db.String(64), default='opencv')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)


class AuditLog(db.Model):
    __tablename__ = 'audit_logs'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True, index=True)
    action = db.Column(db.String(64), nullable=False)
    status = db.Column(db.String(32), nullable=False)
    reason = db.Column(db.String(255))
    ip_address = db.Column(db.String(64))
    user_agent = db.Column(db.Text)
    device_id = db.Column(db.String(128))
    location = db.Column(db.String(128))
    details = db.Column(_json_col())
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class AnomalyLog(db.Model):
    __tablename__ = 'anomaly_logs'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True, index=True)
    anomaly_type = db.Column(db.String(64), nullable=False)
    severity = db.Column(db.String(16), default='medium')
    description = db.Column(db.Text)
    evidence = db.Column(_json_col())
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    resolved = db.Column(db.Boolean, default=False)


class Credential(db.Model):
    __tablename__ = 'credentials'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    credential_type = db.Column(db.String(50), nullable=False)
    credential_hash = db.Column(db.String(255), unique=True, nullable=False)
    qr_code_data = db.Column(db.Text)
    issued_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    usage_count = db.Column(db.Integer, default=0)
    last_used_at = db.Column(db.DateTime)
    last_used_location = db.Column(db.String(100))


class AccessLog(db.Model):
    __tablename__ = 'access_logs'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    credential_id = db.Column(db.Integer, db.ForeignKey('credentials.id'), nullable=True)
    entry_point = db.Column(db.String(100), nullable=False)
    access_status = db.Column(db.String(50), default='pending')
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    face_match_confidence = db.Column(db.Float)
    credential_valid = db.Column(db.Boolean)
    notes = db.Column(db.Text)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'entry_point': self.entry_point,
            'access_status': self.access_status,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'face_match_confidence': self.face_match_confidence,
            'credential_valid': self.credential_valid,
            'notes': self.notes,
        }


class SuspiciousActivity(db.Model):
    __tablename__ = 'suspicious_activities'

    id = db.Column(db.Integer, primary_key=True)
    access_log_id = db.Column(db.Integer, db.ForeignKey('access_logs.id'), nullable=False)
    incident_type = db.Column(db.String(100), nullable=False)
    severity = db.Column(db.String(20), default='medium')
    description = db.Column(db.Text)
    evidence = db.Column(_json_col())
    detected_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(50), default='open')
    resolution_notes = db.Column(db.Text)


class AuditTrail(db.Model):
    __tablename__ = 'audit_trail'

    id = db.Column(db.Integer, primary_key=True)
    action = db.Column(db.String(100), nullable=False)
    entity_type = db.Column(db.String(50))
    entity_id = db.Column(db.Integer)
    performed_by = db.Column(db.String(100))
    details = db.Column(_json_col())
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
