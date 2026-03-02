from flask import Flask, render_template, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os
import random
from dotenv import load_dotenv



# Load environment variables
load_dotenv()

app = Flask(__name__, template_folder='templates')

# Database configuration
"""DATABASE_URL = os.environ.get('DATABASE_URL')
if DATABASE_URL and DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)"""

app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL') or f'sqlite:///teachers.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'pool_recycle': 300,
    'pool_pre_ping': True,
}
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', os.urandom(24))

db = SQLAlchemy(app)


# Teacher Model
class Teacher(db.Model):
    __tablename__ = 'teachers'
    
    id = db.Column(db.Integer, primary_key=True)
    staff_id = db.Column(db.String(20), unique=True, nullable=False)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    subjects = db.Column(db.String(200), nullable=True)  # Optional field for subjects taught
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    qualification = db.Column(db.String(200), nullable=False)
    specialization = db.Column(db.String(200), nullable=False)
    address = db.Column(db.Text, nullable=False)
    has_user_account = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __init__(self, **kwargs):
        super(Teacher, self).__init__(**kwargs)
        if not self.staff_id:
            self.staff_id = self.generate_staff_id()

    def generate_staff_id(self):
        """Generate staff ID: TCH + year + random 4 digits"""
        year = datetime.now().year
        random_num = random.randint(1000, 9999)
        staff_id = f"TCH{year}{random_num}"
        
        # Ensure uniqueness
        while Teacher.query.filter_by(staff_id=staff_id).first():
            random_num = random.randint(1000, 9999)
            staff_id = f"TCH{year}{random_num}"
        
        return staff_id

    def to_dict(self):
        return {
            'id': self.id,
            'staff_id': self.staff_id,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'full_name': f"{self.first_name} {self.last_name}",
            'subjects': self.subjects,
            'email': self.email,
            'phone': self.phone,
            'qualification': self.qualification,
            'specialization': self.specialization,
            'address': self.address,
            'has_user_account': self.has_user_account,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

# Create tables
with app.app_context():
    db.create_all()
    print("Database created successfully!")

# Routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/teachers', methods=['POST'])
def create_teacher():
    """Create a new teacher"""
    try:
        data = request.json
        
        # Validate required fields
        required = ['first_name', 'last_name', 'email', 'phone', 
                   'qualification', 'specialization', 'address']
        
        for field in required:
            if not data.get(field):
                return jsonify({
                    'success': False,
                    'message': f'{field} is required'
                }), 400
        
        # Check if email exists
        if Teacher.query.filter_by(email=data['email']).first():
            return jsonify({
                'success': False,
                'message': 'Email already exists'
            }), 400
        
        # Create teacher
        teacher = Teacher(
            first_name=data['first_name'],
            last_name=data['last_name'],
            subjects=data.get('subjects', ''),  # Optional field
            email=data['email'],
            phone=data['phone'],
            qualification=data['qualification'],
            specialization=data['specialization'],
            address=data['address'],
            has_user_account=data.get('create_user_account', False)
        )
        
        db.session.add(teacher)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Teacher registered successfully! Staff ID: {teacher.staff_id}',
            'teacher': teacher.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/teachers', methods=['GET'])
def get_teachers():
    """Get all teachers"""
    teachers = Teacher.query.all()
    return jsonify([t.to_dict() for t in teachers])

@app.route('/api/teachers/<int:id>', methods=['GET'])
def get_teacher(id):
    """Get single teacher"""
    teacher = Teacher.query.get_or_404(id)
    return jsonify(teacher.to_dict())

@app.route('/health')
def health():
    return jsonify({'status': 'ok'})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)