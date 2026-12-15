"""
Cleanup Script for Duplicate Student and Attendance Records
=============================================================

This script identifies and removes duplicate student records and attendance entries
from the database. It should be run BEFORE implementing unique constraints.

Usage:
    python cleanup_duplicates.py [--dry-run]

Options:
    --dry-run    Show what would be deleted without actually deleting
"""

from app import create_app
from models import db, User, Student, Attendance
from sqlalchemy import func
from datetime import datetime, timedelta
import sys

def find_duplicate_students():
    """Find students with same name (case-insensitive) and class"""
    app = create_app()
    
    with app.app_context():
        # Find duplicates by grouping on lowercase name and class
        duplicates = db.session.query(
            func.lower(User.name).label('name_lower'),
            Student.kelas,
            func.count(User.id).label('count')
        ).join(Student).filter(
            User.role == 'student'
        ).group_by(
            func.lower(User.name),
            Student.kelas
        ).having(
            func.count(User.id) > 1
        ).all()
        
        return duplicates

def get_duplicate_user_ids(name_lower, kelas):
    """Get all user IDs for a given name and class combination"""
    app = create_app()
    
    with app.app_context():
        users = User.query.join(Student).filter(
            func.lower(User.name) == name_lower,
            User.role == 'student',
            Student.kelas == kelas
        ).order_by(User.created_at.asc()).all()
        
        return users

def find_duplicate_attendances():
    """Find duplicate attendance records (same user, same day)"""
    app = create_app()
    
    with app.app_context():
        from models import JAKARTA_TZ
        
        # Get all attendances
        all_attendances = Attendance.query.order_by(Attendance.timestamp).all()
        
        # Group by user_id and date
        attendance_by_user_date = {}
        duplicates = []
        
        for att in all_attendances:
            date_only = att.timestamp.date()
            key = (att.user_id, date_only)
            
            if key not in attendance_by_user_date:
                attendance_by_user_date[key] = []
            
            attendance_by_user_date[key].append(att)
        
        # Find duplicates (more than 1 attendance per user per day)
        for key, att_list in attendance_by_user_date.items():
            if len(att_list) > 1:
                duplicates.append({
                    'user_id': key[0],
                    'date': key[1],
                    'count': len(att_list),
                    'attendances': att_list
                })
        
        return duplicates

def cleanup_students(dry_run=True):
    """Remove duplicate students, keeping the oldest record and merging attendance"""
    app = create_app()
    
    with app.app_context():
        duplicates = find_duplicate_students()
        
        print("\n" + "="*70)
        print("DUPLICATE STUDENTS REPORT")
        print("="*70)
        
        if not duplicates:
            print("[OK] No duplicate students found!")
            return 0
        
        print(f"\nFound {len(duplicates)} duplicate student groups:\n")
        
        total_to_delete = 0
        total_attendance_merged = 0
        
        for dup in duplicates:
            name_lower = dup.name_lower
            kelas = dup.kelas
            count = dup.count
            
            users = get_duplicate_user_ids(name_lower, kelas)
            
            # Keep the first (oldest), delete the rest
            to_keep = users[0]
            to_delete = users[1:]
            
            print(f"[*] Name: {to_keep.name} | Class: {kelas} | Duplicates: {count}")
            print(f"   [KEEP] {to_keep.name} (ID: {to_keep.id}, Created: {to_keep.created_at})")
            
            for user in to_delete:
                print(f"   [DELETE] {user.name} (ID: {user.id}, Created: {user.created_at})")
                
                # Get all attendance records from duplicate student
                duplicate_attendances = Attendance.query.filter_by(user_id=user.id).all()
                
                if duplicate_attendances:
                    print(f"      -> Merging {len(duplicate_attendances)} attendance records...")
                    
                    merged_count = 0
                    skipped_count = 0
                    
                    for att in duplicate_attendances:
                        # Check if attendance for this date already exists in kept student
                        att_date = att.timestamp.date()
                        day_start = att.timestamp.replace(hour=0, minute=0, second=0, microsecond=0)
                        day_end = day_start + timedelta(days=1)
                        
                        existing_att = Attendance.query.filter(
                            Attendance.user_id == to_keep.id,
                            Attendance.timestamp >= day_start,
                            Attendance.timestamp < day_end
                        ).first()
                        
                        if not existing_att:
                            # Transfer attendance to kept student
                            if not dry_run:
                                att.user_id = to_keep.id
                            merged_count += 1
                            print(f"         [MERGE] {att.timestamp.strftime('%Y-%m-%d %H:%M')} -> {to_keep.name}")
                        else:
                            # Skip because attendance already exists for this date
                            skipped_count += 1
                            print(f"         [SKIP] {att.timestamp.strftime('%Y-%m-%d %H:%M')} (already exists)")
                    
                    total_attendance_merged += merged_count
                    print(f"      -> Merged: {merged_count}, Skipped: {skipped_count}")
                
                total_to_delete += 1
                
                if not dry_run:
                    # Delete remaining attendance records (those that were skipped/duplicates)
                    Attendance.query.filter_by(user_id=user.id).delete()
                    # Delete student record
                    Student.query.filter_by(id=user.id).delete()
                    # Delete user record
                    db.session.delete(user)
            
            print()
        
        if not dry_run:
            db.session.commit()
            print(f"[OK] Deleted {total_to_delete} duplicate students")
            print(f"[OK] Merged {total_attendance_merged} attendance records to kept students")
        else:
            print(f"DRY RUN: Would delete {total_to_delete} duplicate students")
            print(f"DRY RUN: Would merge {total_attendance_merged} attendance records")
            print("Run without --dry-run to actually delete")
        
        return total_to_delete

def cleanup_attendances(dry_run=True):
    """Remove duplicate attendance records, keeping the first one per day"""
    app = create_app()
    
    with app.app_context():
        duplicates = find_duplicate_attendances()
        
        print("\n" + "="*70)
        print("DUPLICATE ATTENDANCE REPORT")
        print("="*70)
        
        if not duplicates:
            print("[OK] No duplicate attendance records found!")
            return 0
        
        print(f"\nFound {len(duplicates)} days with duplicate attendance:\n")
        
        total_to_delete = 0
        
        for dup in duplicates:
            user_id = dup['user_id']
            date = dup['date']
            count = dup['count']
            att_list = dup['attendances']
            
            user = User.query.get(user_id)
            user_name = user.name if user else "Unknown"
            
            # Keep the first (earliest), delete the rest
            to_keep = att_list[0]
            to_delete = att_list[1:]
            
            print(f"[*] User: {user_name} | Date: {date} | Count: {count}")
            print(f"   [KEEP] {to_keep.timestamp}")
            
            for att in to_delete:
                print(f"   [DELETE] {att.timestamp}")
                total_to_delete += 1
                
                if not dry_run:
                    db.session.delete(att)
            
            print()
        
        if not dry_run:
            db.session.commit()
            print(f"[OK] Deleted {total_to_delete} duplicate attendance records")
        else:
            print(f"DRY RUN: Would delete {total_to_delete} duplicate attendance records")
            print("Run without --dry-run to actually delete")
        
        return total_to_delete

def main():
    dry_run = '--dry-run' in sys.argv
    
    print("\n" + "="*70)
    print("CLEANUP DUPLICATE DATA SCRIPT")
    print("="*70)
    
    if dry_run:
        print("\n[!] DRY RUN MODE - No changes will be made")
    else:
        print("\n[!] WARNING: This will PERMANENTLY delete duplicate data!")
        response = input("Are you sure you want to continue? (yes/no): ")
        if response.lower() != 'yes':
            print("Aborted.")
            return
    
    print("\nStarting cleanup process...\n")
    
    # Cleanup students first
    students_deleted = cleanup_students(dry_run)
    
    # Then cleanup attendances
    attendances_deleted = cleanup_attendances(dry_run)
    
    print("\n" + "="*70)
    print("SUMMARY")
    print("="*70)
    print(f"Students cleaned: {students_deleted}")
    print(f"Attendance records cleaned: {attendances_deleted}")
    
    if dry_run:
        print("\n[!] This was a DRY RUN. No changes were made.")
        print("Run again without --dry-run to actually delete duplicates.")
    else:
        print("\n[OK] Cleanup completed successfully!")
    
    print("="*70 + "\n")

if __name__ == '__main__':
    main()
