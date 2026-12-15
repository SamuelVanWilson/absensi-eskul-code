from flask import Flask
from flask_cors import CORS
from config import Config
from models import db

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    CORS(app)
    db.init_app(app)

    from routes.views import views
    from routes.api import api

    app.register_blueprint(views)
    app.register_blueprint(api)

    with app.app_context():
        db.create_all()
        from models import create_default_admin
        create_default_admin()

    return app

app = create_app()

if __name__ == '__main__':
    import socket

    hostname = socket.gethostname()
    local_ip = socket.gethostbyname(hostname)

    print("\n" + "="*50)
    print("Sistem Absensi Ekskul Coding")
    print("="*50)
    print(f"Server berjalan di:")
    print(f"   Local:   http://localhost:5000")
    print(f"   Network: http://{local_ip}:5000")
    print("="*50)
    print(f"Admin Dashboard: http://{local_ip}:5000/admin")
    print(f"Halaman Absen:   http://{local_ip}:5000/absen")
    print("="*50 + "\n")

    app.run(host='0.0.0.0', port=5000, debug=True)
