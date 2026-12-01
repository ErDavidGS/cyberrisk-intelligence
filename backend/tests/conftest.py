import os
from pathlib import Path
os.environ['DATABASE_URL']='sqlite:///'+str(Path(__file__).parent/'test_cyberrisk.sqlite')
os.environ['JWT_SECRET']='test_session_signing_secret_32_chars_long_only_for_tests'
os.environ['AUTOMATION_KEY']='test_automation_key_32_chars_long_only'
os.environ['APP_ENV']='development'
import pytest
from fastapi.testclient import TestClient
from app.core.database import engine,SessionLocal,Base
from app.models import entities
from app.services.seed import seed
from app.main import app

@pytest.fixture()
def db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        seed(session,'admin@example.test','ThisIsATestPassword123!')
        yield session
    Base.metadata.drop_all(engine)

@pytest.fixture()
def client(db):
    with TestClient(app) as test:
        yield test

@pytest.fixture()
def auth_headers(client):
    response=client.post('/api/v1/auth/login',json={'email':'admin@example.test','password':'ThisIsATestPassword123!'})
    assert response.status_code==200,response.text
    return {'Authorization':'Bearer '+response.json()['access_token']}
