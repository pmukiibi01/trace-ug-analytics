# TRACE-UG Analytics Platform

A unified reporting and analytics platform for cold-chain monitoring and epidemiology data in Uganda. This platform provides real-time monitoring, alerting, and comprehensive reporting capabilities for healthcare facilities across the country.

## 🚀 Features

### Core Functionality
- **Epidemiology Surveillance**: Case reporting, disease tracking, and outbreak detection
- **Immunization Management**: Vaccination records, coverage tracking, and vaccine management
- **Cold Chain Monitoring**: Real-time temperature monitoring and device management
- **Inventory Management**: Stock level tracking, low stock alerts, and supply chain optimization
- **Facility Management**: Healthcare facility information and metadata management
- **Alert System**: Comprehensive alerting and notification management
- **Analytics & Reporting**: Advanced analytics, dashboards, and data export capabilities

### Technical Features
- **Modern Web Interface**: React-based responsive dashboard
- **RESTful API**: FastAPI backend with comprehensive documentation
- **Real-time Monitoring**: Live data updates and alerting
- **Geographic Visualization**: Interactive maps and location-based analytics
- **Role-based Access Control**: Secure authentication and authorization
- **Data Export**: Multiple format support (JSON, CSV)
- **Scalable Architecture**: Microservices with Docker containerization

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   React Frontend │    │   FastAPI Backend │    │   PostgreSQL DB │
│   (Port 3000)   │◄──►│   (Port 8000)   │◄──►│   (Port 5432)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Grafana       │    │   Redis Cache   │    │   TimescaleDB   │
│   (Port 3001)   │    │   (Port 6379)   │    │   + PostGIS     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 📋 Prerequisites

- Docker and Docker Compose
- Node.js 18+ (for local development)
- Python 3.11+ (for local development)
- Git

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone <repository-url>
cd trace-ug-analytics
```

### 2. Environment Setup

Create a `.env` file in the root directory:

```bash
# Database Configuration
DATABASE_URL=postgresql://trace_user:trace_password@postgres:5432/trace_ug
REDIS_URL=redis://redis:6379

# DHIS2 Integration
DHIS2_API_URL=http://localhost:8080/api
DHIS2_USERNAME=admin
DHIS2_PASSWORD=district

# Security
SECRET_KEY=your-secret-key-change-in-production
```

### 3. Start the Platform

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f
```

### 4. Access the Application

- **Frontend Dashboard**: http://localhost:3000
- **API Documentation**: http://localhost:8000/docs
- **Grafana Monitoring**: http://localhost:3001 (admin/admin)
- **Prometheus Metrics**: http://localhost:9090

## 🔐 Default Credentials

### Application Login
- **Admin**: username: `admin`, password: `admin123`
- **User**: username: `user`, password: `user123`

### Grafana
- **Username**: `admin`
- **Password**: `admin`

## 📊 Data Structure

### Sample Data Input Files

The platform supports various data input formats. Here are sample file structures:

#### Case Reports (CSV)
```csv
case_id,facility_id,district,disease_code,case_status,age_group,gender,date_onset,date_reported,lab_confirmed,outcome
CASE001,F001,Kampala,CHOLERA,suspected,25-34,M,2024-01-10,2024-01-12,false,
CASE002,F002,Jinja,MALARIA,confirmed,15-24,F,2024-01-11,2024-01-12,true,recovered
```

#### Vaccination Records (CSV)
```csv
record_id,facility_id,district,vaccine_code,vaccine_name,dose_number,age_group,gender,vaccination_date,batch_number,expiry_date
VAC001,F001,Kampala,BCG,Bacillus Calmette-Guérin,1,0-11,M,2024-01-15,BCG2024001,2025-01-15
VAC002,F002,Jinja,OPV,Oral Polio Vaccine,1,0-11,F,2024-01-15,OPV2024001,2025-01-15
```

#### Stock Levels (CSV)
```csv
facility_id,commodity_code,commodity_name,current_stock,minimum_stock,maximum_stock,unit_of_measure,expiry_date,batch_number
F001,MED001,Paracetamol,100,50,200,tablets,2025-01-15,BATCH001
F002,MED002,Amoxicillin,75,25,150,capsules,2024-12-15,BATCH002
```

### Download Sample Data

You can download sample data files from the following links:
- [Sample Case Reports](data/sample_case_reports.csv)
- [Sample Vaccination Records](data/sample_vaccination_records.csv)
- [Sample Stock Levels](data/sample_stock_levels.csv)
- [Sample Temperature Logs](data/sample_temperature_logs.csv)

## 🛠️ Development Setup

### Backend Development

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run development server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Development

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm start
```

### Database Setup

```bash
# Access database
docker-compose exec postgres psql -U trace_user -d trace_ug

# Run migrations (if needed)
alembic upgrade head
```

## 🧪 Testing

### Backend Tests

```bash
cd backend

# Install test dependencies
pip install pytest pytest-cov pytest-asyncio

# Run tests
pytest test_main.py -v --cov=. --cov-report=html

# Run specific test file
pytest test_main.py::test_login_success -v
```

### Frontend Tests

```bash
cd frontend

# Run tests
npm test

# Run tests with coverage
npm test -- --coverage --watchAll=false
```

### Integration Tests

```bash
# Start test environment
docker-compose -f docker-compose.test.yml up -d

# Run integration tests
cd backend
pytest tests/integration/ -v

# Clean up
docker-compose -f docker-compose.test.yml down -v
```

## 📚 API Documentation

### Authentication

All API endpoints require authentication except:
- `POST /api/v1/auth/login`
- `GET /health`
- `GET /`

Include the JWT token in the Authorization header:
```
Authorization: Bearer <your-jwt-token>
```

### Key Endpoints

#### Epidemiology
- `GET /api/v1/epidemiology/case-reports` - Get case reports
- `POST /api/v1/epidemiology/case-reports` - Create case report
- `GET /api/v1/epidemiology/disease-summary` - Get disease summary

#### Immunization
- `GET /api/v1/immunization/vaccination-records` - Get vaccination records
- `POST /api/v1/immunization/vaccination-records` - Create vaccination record
- `GET /api/v1/immunization/vaccine-coverage` - Get vaccine coverage

#### Cold Chain
- `GET /api/v1/cold-chain/temperature-logs` - Get temperature logs
- `POST /api/v1/cold-chain/temperature-logs` - Create temperature log
- `GET /api/v1/cold-chain/alerts` - Get temperature alerts

#### Inventory
- `GET /api/v1/inventory/stock-levels` - Get stock levels
- `POST /api/v1/inventory/stock-levels` - Create/update stock level
- `GET /api/v1/inventory/stock-alerts` - Get stock alerts

#### Analytics
- `GET /api/v1/analytics/dashboard-summary` - Get dashboard summary
- `GET /api/v1/analytics/trends` - Get trend data
- `GET /api/v1/analytics/geographic-data` - Get geographic data
- `GET /api/v1/analytics/export-data` - Export data (admin only)

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://trace_user:trace_password@postgres:5432/trace_ug` |
| `REDIS_URL` | Redis connection string | `redis://redis:6379` |
| `DHIS2_API_URL` | DHIS2 API endpoint | `http://localhost:8080/api` |
| `DHIS2_USERNAME` | DHIS2 username | `admin` |
| `DHIS2_PASSWORD` | DHIS2 password | `district` |
| `SECRET_KEY` | JWT secret key | `your-secret-key-change-in-production` |
| `DEBUG` | Enable debug mode | `True` |

### Database Configuration

The platform uses PostgreSQL with the following extensions:
- **TimescaleDB**: For time-series data (temperature logs)
- **PostGIS**: For geographic data and spatial queries

### Security Configuration

- JWT-based authentication
- Role-based access control (admin/user)
- District-based data filtering
- HTTPS support in production

## 📈 Monitoring and Observability

### Grafana Dashboards

Access Grafana at http://localhost:3001 to view:
- System performance metrics
- Application health status
- Database performance
- User activity monitoring

### Prometheus Metrics

Access Prometheus at http://localhost:9090 to view:
- Application metrics
- System metrics
- Custom business metrics

### Logging

Structured logging is implemented using:
- **Backend**: Python structlog
- **Frontend**: Console logging
- **Docker**: Container logs via docker-compose

## 🚀 Deployment

### Production Deployment

1. **Environment Setup**
   ```bash
   # Set production environment variables
   export ENVIRONMENT=production
   export SECRET_KEY=your-production-secret-key
   export DATABASE_URL=postgresql://user:pass@prod-db:5432/trace_ug
   ```

2. **Docker Deployment**
   ```bash
   # Build production images
   docker-compose -f docker-compose.yml -f docker-compose.prod.yml build

   # Deploy to production
   docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
   ```

3. **Database Migration**
   ```bash
   # Run database migrations
   docker-compose exec backend alembic upgrade head
   ```

### CI/CD Pipeline

The platform includes a comprehensive GitHub Actions workflow that:
- Runs backend and frontend tests
- Performs security scanning
- Builds and pushes Docker images
- Deploys to staging and production
- Sends deployment notifications

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Guidelines

- Follow PEP 8 for Python code
- Use ESLint for JavaScript/React code
- Write comprehensive tests
- Update documentation as needed
- Follow semantic versioning

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

For support and questions:
- Create an issue in the GitHub repository
- Contact the development team
- Check the documentation wiki

## 🗺️ Roadmap

### Phase 1 (Current)
- ✅ Core platform setup
- ✅ Basic CRUD operations
- ✅ Authentication and authorization
- ✅ Dashboard and analytics

### Phase 2 (Next)
- 🔄 DHIS2 integration
- 🔄 Advanced reporting
- 🔄 Mobile application
- 🔄 Offline support

### Phase 3 (Future)
- 📋 Machine learning integration
- 📋 Advanced analytics
- 📋 Multi-language support
- 📋 API marketplace

## 🙏 Acknowledgments

- Uganda Ministry of Health
- DHIS2 Community
- Open source contributors
- Healthcare workers and data managers

---

**TRACE-UG Analytics Platform** - Empowering healthcare data management in Uganda 🇺🇬