import pytest
from app import create_app
from app.extensions import db
from app.models import User
from config import Config

class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:' # Uses RAM so it doesn't mess up your real DB
    WTF_CSRF_ENABLED = False

@pytest.fixture
def client():
    """Sets up a test client and a fresh database for each test."""
    app = create_app(TestConfig)
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
            yield client
            db.drop_all()

def test_register_user(client):
    """Test if a user can successfully register."""
    response = client.post('/auth/register', data={
        'username': 'testuser',
        'password': 'password123'
    }, follow_redirects=True)
    
    assert response.status_code == 200
    assert b'Login' in response.data # Should redirect to login page

    # Check if user is actually in the database
    with client.application.app_context():
        user = User.query.filter_by(username='testuser').first()
        assert user is not None
        assert user.password_hash != 'password123' # Ensure it's hashed!

def test_login_user(client):
    """Test if a registered user can log in."""
    # First, register a user
    client.post('/auth/register', data={'username': 'loginuser', 'password': 'mypassword'})
    
    # Attempt to log in
    response = client.post('/auth/login', data={
        'username': 'loginuser',
        'password': 'mypassword'
    }, follow_redirects=True)
    
    assert response.status_code == 200
    # If logged in, the navbar should show "Hello, loginuser" or "Logout"
    assert b'Logout' in response.data