from flask import Blueprint, request, jsonify, send_file
from models import db, User, Student, Attendance, AVAILABLE_CLASSES
from datetime import datetime, timedelta
from io import BytesIO
import uuid

api = Blueprint('api', __name__, url_prefix='/api')


@api.route('/admin/login', methods=['POST'])
def admin_login():
    """Admin login with username and password"""
    try:
        data = request.get_json()

        if not data:
            return jsonify({'success': False, 'message': 'No data provided'}), 400

        username = data.get('username', '').strip()
        password = data.get('password', '')

        if not username or not password:
            return jsonify({'success': False, 'message': 'Username dan password harus diisi'}), 400

        user = User.query.filter_by(name=username, role='admin').first()

        if not user:
            return jsonify({'success': False, 'message': 'Username tidak ditemukan'}), 401

        if user.password != password:
            return jsonify({'success': False, 'message': 'Password salah'}), 401

        return jsonify({
            'success': True,
            'message': 'Login berhasil',
            'data': {
                'id': user.id,
                'username': user.name,
                'role': user.role
            }
        }), 200

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@api.route('/classes', methods=['GET'])
def get_classes():
    """Get available classes for student registration"""
    return jsonify({
        'success': True,
        'data': AVAILABLE_CLASSES
    }), 200


@api.route('/register', methods=['POST'])
def register():
    """Register a new student or return existing student data (case-insensitive)"""
    try:
        from sqlalchemy import func
        
        data = request.get_json()

        if not data:
            return jsonify({'success': False, 'message': 'No data provided'}), 400

        nama = data.get('nama', '').strip()
        kelas = data.get('kelas', '').strip()

        if not nama or not kelas:
            return jsonify({'success': False, 'message': 'Nama dan kelas harus diisi'}), 400

        # Case-insensitive search for existing student
        # This allows students to use different phones and prevents duplicates
        existing = User.query.join(Student).filter(
            func.lower(User.name) == func.lower(nama),
            User.role == 'student',
            Student.kelas == kelas
        ).first()

        if existing:
            # Return existing student data instead of creating duplicate
            # This enables multi-device support
            return jsonify({
                'success': True,
                'message': 'Data siswa ditemukan',
                'data': existing.to_dict()
            }), 200

        # Create new student if not exists
        user_id = str(uuid.uuid4())

        user = User(
            id=user_id,
            name=nama,
            password=None,  # Students don't have passwords
            role='student'
        )
        db.session.add(user)

        student = Student(
            id=user_id,
            kelas=kelas
        )
        db.session.add(student)

        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Registrasi berhasil',
            'data': user.to_dict()
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500

@api.route('/attendance', methods=['POST'])
def record_attendance():
    """Record student attendance with enhanced duplicate prevention"""
    try:
        from models import JAKARTA_TZ

        data = request.get_json()

        if not data:
            return jsonify({'success': False, 'message': 'No data provided'}), 400

        user_id = data.get('student_id') or data.get('id')  # Support both for backward compatibility

        if not user_id:
            return jsonify({'success': False, 'message': 'User ID required'}), 400

        user = User.query.filter_by(id=user_id, role='student').first()
        if not user:
            return jsonify({'success': False, 'message': 'Siswa tidak ditemukan'}), 404

        now_jakarta = datetime.now(JAKARTA_TZ)
        today_start = now_jakarta.replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = today_start + timedelta(days=1)

        # Enhanced duplicate check - get all attendances for today
        existing_attendances = Attendance.query.filter(
            Attendance.user_id == user_id,
            Attendance.timestamp >= today_start,
            Attendance.timestamp < today_end
        ).all()

        if existing_attendances:
            # Use the first attendance record
            existing = existing_attendances[0]
            
            # If there are multiple, clean them up (keep only the first)
            if len(existing_attendances) > 1:
                for duplicate in existing_attendances[1:]:
                    db.session.delete(duplicate)
                db.session.commit()
            
            return jsonify({
                'success': True,
                'message': 'Anda sudah absen hari ini',
                'data': {
                    'nama': user.name,
                    'kelas': user.student.kelas if user.student else None,
                    'timestamp': existing.timestamp.isoformat()
                },
                'already_attended': True
            }), 200

        # Create new attendance record
        attendance = Attendance(user_id=user_id)
        db.session.add(attendance)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Absensi berhasil dicatat',
            'data': {
                'nama': user.name,
                'kelas': user.student.kelas if user.student else None,
                'timestamp': attendance.timestamp.isoformat()
            },
            'already_attended': False
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500

@api.route('/attendance', methods=['GET'])
def get_attendance():
    """Get attendance list (for admin)"""
    try:
        from models import JAKARTA_TZ

        date_str = request.args.get('date')

        if date_str:
            try:
                filter_date = datetime.strptime(date_str, '%Y-%m-%d')
                filter_date = filter_date.replace(tzinfo=JAKARTA_TZ)
            except ValueError:
                filter_date = datetime.now(JAKARTA_TZ)
        else:
            filter_date = datetime.now(JAKARTA_TZ)

        day_start = filter_date.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)

        attendances = Attendance.query.filter(
            Attendance.timestamp >= day_start,
            Attendance.timestamp < day_end
        ).order_by(Attendance.timestamp.desc()).all()

        return jsonify({
            'success': True,
            'data': [a.to_dict() for a in attendances],
            'total': len(attendances),
            'date': day_start.strftime('%Y-%m-%d')
        }), 200

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@api.route('/students', methods=['GET'])
def get_students():
    """Get all students (for admin)"""
    try:
        students = User.query.filter_by(role='student').order_by(User.name).all()

        return jsonify({
            'success': True,
            'data': [s.to_dict() for s in students],
            'total': len(students)
        }), 200

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@api.route('/students/<student_id>', methods=['DELETE'])
def delete_student(student_id):
    """Delete a student and all related attendance records"""
    try:
        # Find the student user
        user = User.query.filter_by(id=student_id, role='student').first()
        
        if not user:
            return jsonify({
                'success': False, 
                'message': 'Siswa tidak ditemukan'
            }), 404
        
        student_name = user.name
        
        Attendance.query.filter_by(user_id=student_id).delete()
        Student.query.filter_by(id=student_id).delete()
        db.session.delete(user)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Siswa {student_name} berhasil dihapus',
            'data': {
                'deleted_id': student_id,
                'deleted_name': student_name
            }
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False, 
            'message': f'Gagal menghapus siswa: {str(e)}'
        }), 500

@api.route('/export', methods=['GET'])
def export_attendance():
    """Export attendance data to Excel in matrix format (students x dates)"""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
        from models import JAKARTA_TZ
        from collections import defaultdict

        start_date_str = request.args.get('start_date')
        end_date_str = request.args.get('end_date')

        if start_date_str:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
                start_date = start_date.replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=JAKARTA_TZ)
            except ValueError:
                start_date = datetime.now(JAKARTA_TZ).replace(hour=0, minute=0, second=0, microsecond=0)
        else:
            start_date = (datetime.now(JAKARTA_TZ) - timedelta(days=180)).replace(hour=0, minute=0, second=0, microsecond=0)

        if end_date_str:
            try:
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
                end_date = end_date.replace(hour=23, minute=59, second=59, tzinfo=JAKARTA_TZ)
            except ValueError:
                end_date = datetime.now(JAKARTA_TZ).replace(hour=23, minute=59, second=59)
        else:
            end_date = datetime.now(JAKARTA_TZ).replace(hour=23, minute=59, second=59)

        attendances = Attendance.query.filter(
            Attendance.timestamp >= start_date,
            Attendance.timestamp <= end_date
        ).order_by(Attendance.timestamp).all()

        students = User.query.filter_by(role='student').order_by(User.name).all()
        students_with_class = []
        for user in students:
            if user.student:
                students_with_class.append(user)
        students_with_class.sort(key=lambda u: (u.student.kelas, u.name))

        attendance_dates = set()
        for att in attendances:
            date_only = att.timestamp.date()
            attendance_dates.add(date_only)

        sorted_dates = sorted(list(attendance_dates))

        attendance_matrix = defaultdict(lambda: defaultdict(bool))
        for att in attendances:
            date_only = att.timestamp.date()
            attendance_matrix[att.user_id][date_only] = True

        wb = Workbook()
        ws = wb.active
        ws.title = "Data Kehadiran"

        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="8B0000", end_color="8B0000", fill_type="solid")
        date_fill = PatternFill(start_color="FF0000", end_color="FF0000", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center")
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        total_cols = 3 + len(sorted_dates)  # No, Nama, Kelas + date columns
        ws.merge_cells(f'A1:{chr(64 + total_cols)}1')
        ws['A1'] = "Data Kehadiran Ekskul Coding"
        ws['A1'].font = Font(bold=True, size=14)
        ws['A1'].alignment = Alignment(horizontal="center")

        ws.merge_cells(f'A2:{chr(64 + total_cols)}2')
        ws['A2'] = f"Periode: {start_date.strftime('%d/%m/%Y')} - {end_date.strftime('%d/%m/%Y')}"
        ws['A2'].alignment = Alignment(horizontal="center")

        ws.merge_cells(f'D3:{chr(64 + total_cols)}3')
        ws['D3'] = "Tanggal"
        ws['D3'].font = header_font
        ws['D3'].fill = date_fill
        ws['D3'].alignment = header_alignment
        ws['D3'].border = thin_border

        ws.cell(row=4, column=1, value="No").font = header_font
        ws.cell(row=4, column=1).fill = header_fill
        ws.cell(row=4, column=1).alignment = header_alignment
        ws.cell(row=4, column=1).border = thin_border

        ws.cell(row=4, column=2, value="Nama").font = header_font
        ws.cell(row=4, column=2).fill = header_fill
        ws.cell(row=4, column=2).alignment = header_alignment
        ws.cell(row=4, column=2).border = thin_border

        ws.cell(row=4, column=3, value="Kelas").font = header_font
        ws.cell(row=4, column=3).fill = header_fill
        ws.cell(row=4, column=3).alignment = header_alignment
        ws.cell(row=4, column=3).border = thin_border

        for col_idx, date in enumerate(sorted_dates, 4):
            cell = ws.cell(row=4, column=col_idx, value=date.strftime('%d/%m/%Y'))
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border

        for row_idx, user in enumerate(students_with_class, 5):
            ws.cell(row=row_idx, column=1, value=row_idx - 4).border = thin_border

            ws.cell(row=row_idx, column=2, value=user.name).border = thin_border

            cell = ws.cell(row=row_idx, column=3, value=user.student.kelas if user.student else '')
            cell.border = thin_border
            cell.alignment = Alignment(horizontal="center")

            for col_idx, date in enumerate(sorted_dates, 4):
                attended = attendance_matrix[user.id][date]
                cell = ws.cell(row=row_idx, column=col_idx, value="HADIR" if attended else "")
                cell.border = thin_border
                cell.alignment = Alignment(horizontal="center")
                if attended:
                    cell.font = Font(bold=True)

        ws.column_dimensions['A'].width = 5
        ws.column_dimensions['B'].width = 30
        ws.column_dimensions['C'].width = 15

        for col_idx in range(4, 4 + len(sorted_dates)):
            ws.column_dimensions[chr(64 + col_idx)].width = 12

        output = BytesIO()
        wb.save(output)
        output.seek(0)

        filename = f"kehadiran_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}.xlsx"

        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
