"""
Test suite for TRACE-UG Analytics Platform
"""

import pytest
import asyncio
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import patch, MagicMock

from main import app
from database import Base, get_db
from routers.auth import create_access_token

# Test database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(scope="module")
def setup_database():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def auth_headers():
    token = create_access_token(data={"sub": "admin"})
    return {"Authorization": f"Bearer {token}"}

def test_root_endpoint(client):
    """Test root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    assert "TRACE-UG Analytics Platform" in response.json()["message"]

def test_health_check(client):
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_login_success(client):
    """Test successful login"""
    response = client.post("/api/v1/auth/login", json={
        "username": "admin",
        "password": "admin123"
    })
    assert response.status_code == 200
    assert "access_token" in response.json()

def test_login_failure(client):
    """Test failed login"""
    response = client.post("/api/v1/auth/login", json={
        "username": "admin",
        "password": "wrongpassword"
    })
    assert response.status_code == 401

def test_get_current_user(client, auth_headers):
    """Test getting current user"""
    response = client.get("/api/v1/auth/me", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["username"] == "admin"

def test_create_case_report(client, auth_headers, setup_database):
    """Test creating a case report"""
    case_data = {
        "case_id": "CASE001",
        "facility_id": "F001",
        "district": "Kampala",
        "disease_code": "CHOLERA",
        "case_status": "suspected",
        "date_reported": "2024-01-15"
    }
    
    response = client.post("/api/v1/epidemiology/case-reports", 
                          json=case_data, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["case_id"] == "CASE001"

def test_get_case_reports(client, auth_headers, setup_database):
    """Test getting case reports"""
    response = client.get("/api/v1/epidemiology/case-reports", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_create_vaccination_record(client, auth_headers, setup_database):
    """Test creating a vaccination record"""
    vaccine_data = {
        "record_id": "VAC001",
        "facility_id": "F001",
        "district": "Kampala",
        "vaccine_code": "BCG",
        "vaccine_name": "Bacillus Calmette-Guérin",
        "dose_number": 1,
        "vaccination_date": "2024-01-15"
    }
    
    response = client.post("/api/v1/immunization/vaccination-records", 
                          json=vaccine_data, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["record_id"] == "VAC001"

def test_create_temperature_log(client, auth_headers, setup_database):
    """Test creating a temperature log"""
    temp_data = {
        "device_id": "TEMP001",
        "facility_id": "F001",
        "temperature_celsius": 4.5
    }
    
    response = client.post("/api/v1/cold-chain/temperature-logs", 
                          json=temp_data, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["device_id"] == "TEMP001"

def test_create_stock_level(client, auth_headers, setup_database):
    """Test creating a stock level"""
    stock_data = {
        "facility_id": "F001",
        "commodity_code": "MED001",
        "commodity_name": "Paracetamol",
        "current_stock": 100,
        "minimum_stock": 50,
        "maximum_stock": 200
    }
    
    response = client.post("/api/v1/inventory/stock-levels", 
                          json=stock_data, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["commodity_code"] == "MED001"

def test_create_facility(client, auth_headers, setup_database):
    """Test creating a facility"""
    facility_data = {
        "facility_id": "F002",
        "facility_name": "Test Health Center",
        "facility_type": "Health Center",
        "district": "Kampala",
        "region": "Central"
    }
    
    response = client.post("/api/v1/facilities/facilities", 
                          json=facility_data, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["facility_id"] == "F002"

def test_get_facilities(client, auth_headers, setup_database):
    """Test getting facilities"""
    response = client.get("/api/v1/facilities/facilities", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_create_alert(client, auth_headers, setup_database):
    """Test creating an alert"""
    alert_data = {
        "alert_type": "temperature_alert",
        "severity": "high",
        "title": "High Temperature Alert",
        "description": "Temperature exceeded threshold",
        "facility_id": "F001",
        "district": "Kampala"
    }
    
    response = client.post("/api/v1/alerts/alerts", 
                          json=alert_data, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["alert_type"] == "temperature_alert"

def test_get_dashboard_summary(client, auth_headers, setup_database):
    """Test getting dashboard summary"""
    response = client.get("/api/v1/analytics/dashboard-summary", headers=auth_headers)
    assert response.status_code == 200
    assert "total_facilities" in response.json()

def test_get_trends(client, auth_headers, setup_database):
    """Test getting trends data"""
    response = client.get("/api/v1/analytics/trends?days=30", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_get_geographic_data(client, auth_headers, setup_database):
    """Test getting geographic data"""
    response = client.get("/api/v1/analytics/geographic-data?days=30", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_unauthorized_access(client):
    """Test unauthorized access to protected endpoints"""
    response = client.get("/api/v1/epidemiology/case-reports")
    assert response.status_code == 401

def test_invalid_token(client):
    """Test access with invalid token"""
    headers = {"Authorization": "Bearer invalid_token"}
    response = client.get("/api/v1/epidemiology/case-reports", headers=headers)
    assert response.status_code == 401

def test_export_data_admin_only(client, auth_headers, setup_database):
    """Test data export requires admin access"""
    response = client.get("/api/v1/analytics/export-data?data_type=cases", headers=auth_headers)
    assert response.status_code == 200

def test_export_data_non_admin(client, setup_database):
    """Test data export fails for non-admin users"""
    # Create token for non-admin user
    token = create_access_token(data={"sub": "user"})
    headers = {"Authorization": f"Bearer {token}"}
    
    response = client.get("/api/v1/analytics/export-data?data_type=cases", headers=headers)
    assert response.status_code == 403

if __name__ == "__main__":
    pytest.main([__file__])