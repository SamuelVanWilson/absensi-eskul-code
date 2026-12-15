from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone, timedelta

db = SQLAlchemy()

JAKARTA_TZ = timezone(timedelta(hours=7))

AVAILABLE_CLASSES = ['10 RPL 1', '10 RPL 2', '11 RPL 1', '11 RPL 2']

def get_jakarta_time():
    """Get current time in Jakarta timezone"""
    return datetime.now(JAKARTA_TZ)


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.String(36), primary_key=True)  # UUID for both admin and students
    name = db.Column(db.String(100), nullable=False)  # Username for admin, Nama for student
    password = db.Column(db.String(100), nullable=True)  # Only for admins, null for students
    role = db.Column(db.String(20), nullable=False)  # 'admin' or 'student'
    created_at = db.Column(db.DateTime, default=get_jakarta_time)

    student = db.relationship('Student', backref='user', uselist=False, lazy=True)
    attendances = db.relationship('Attendance', backref='user', lazy=True)

    def to_dict(self):
        result = {
            'id': self.id,
            'name': self.name,
            'role': self.role,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

        if self.role == 'student' and self.student:
            result['kelas'] = self.student.kelas

        return result


def create_default_admin():
    """Create default admin if not exists - must be called within app context"""
    import uuid
    existing = User.query.filter_by(role='admin', name='admin').first()
    if not existing:
        admin = User(
            id=str(uuid.uuid4()),
            name='admin',
            password='admin123',  # Default password
            role='admin'
        )
        db.session.add(admin)
        db.session.commit()
        print("Default admin created: username='admin', password='admin123'")



class Student(db.Model):
    __tablename__ = 'students'

    id = db.Column(db.String(36), db.ForeignKey('users.id'), primary_key=True)
    kelas = db.Column(db.String(20), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'kelas': self.kelas,
            'nama': self.user.name if self.user else None
        }


class Attendance(db.Model):
    __tablename__ = 'attendances'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=get_jakarta_time)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'nama': self.user.name if self.user else None,
            'kelas': self.user.student.kelas if self.user and self.user.student else None,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None
        }
