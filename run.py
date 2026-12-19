from app import create_app, db
from app.extensions import socketio

app = create_app()

if __name__ == '__main__':
    with app.app_context():
        db.create_all() # Creates the database tables if they don't exist
    # Run with socketio for real-time capabilities if needed
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)
    