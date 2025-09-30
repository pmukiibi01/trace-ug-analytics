-- Enable PostGIS extension
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS timescaledb;

-- Create schemas
CREATE SCHEMA IF NOT EXISTS epidemiology;
CREATE SCHEMA IF NOT EXISTS immunization;
CREATE SCHEMA IF NOT EXISTS cold_chain;
CREATE SCHEMA IF NOT EXISTS inventory;

-- Create tables for epidemiology data
CREATE TABLE IF NOT EXISTS epidemiology.case_reports (
    id SERIAL PRIMARY KEY,
    case_id VARCHAR(50) UNIQUE NOT NULL,
    facility_id VARCHAR(50) NOT NULL,
    district VARCHAR(100) NOT NULL,
    disease_code VARCHAR(20) NOT NULL,
    case_status VARCHAR(20) NOT NULL,
    age_group VARCHAR(20),
    gender VARCHAR(10),
    date_onset DATE,
    date_reported DATE NOT NULL,
    lab_confirmed BOOLEAN DEFAULT FALSE,
    outcome VARCHAR(20),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create tables for immunization data
CREATE TABLE IF NOT EXISTS immunization.vaccination_records (
    id SERIAL PRIMARY KEY,
    record_id VARCHAR(50) UNIQUE NOT NULL,
    facility_id VARCHAR(50) NOT NULL,
    district VARCHAR(100) NOT NULL,
    vaccine_code VARCHAR(20) NOT NULL,
    vaccine_name VARCHAR(100) NOT NULL,
    dose_number INTEGER NOT NULL,
    age_group VARCHAR(20),
    gender VARCHAR(10),
    vaccination_date DATE NOT NULL,
    batch_number VARCHAR(50),
    expiry_date DATE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create tables for cold chain monitoring
CREATE TABLE IF NOT EXISTS cold_chain.temperature_logs (
    id SERIAL PRIMARY KEY,
    device_id VARCHAR(50) NOT NULL,
    facility_id VARCHAR(50) NOT NULL,
    temperature_celsius DECIMAL(5,2) NOT NULL,
    humidity_percent DECIMAL(5,2),
    battery_level INTEGER,
    recorded_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    alert_triggered BOOLEAN DEFAULT FALSE,
    alert_type VARCHAR(50)
);

-- Create tables for inventory management
CREATE TABLE IF NOT EXISTS inventory.stock_levels (
    id SERIAL PRIMARY KEY,
    facility_id VARCHAR(50) NOT NULL,
    commodity_code VARCHAR(50) NOT NULL,
    commodity_name VARCHAR(100) NOT NULL,
    current_stock INTEGER NOT NULL,
    minimum_stock INTEGER NOT NULL,
    maximum_stock INTEGER NOT NULL,
    unit_of_measure VARCHAR(20),
    last_updated TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expiry_date DATE,
    batch_number VARCHAR(50)
);

-- Create tables for facility metadata
CREATE TABLE IF NOT EXISTS facilities (
    id SERIAL PRIMARY KEY,
    facility_id VARCHAR(50) UNIQUE NOT NULL,
    facility_name VARCHAR(200) NOT NULL,
    facility_type VARCHAR(50) NOT NULL,
    district VARCHAR(100) NOT NULL,
    region VARCHAR(100) NOT NULL,
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    location GEOMETRY(POINT, 4326),
    contact_person VARCHAR(100),
    contact_phone VARCHAR(20),
    contact_email VARCHAR(100),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create alerts table
CREATE TABLE IF NOT EXISTS alerts (
    id SERIAL PRIMARY KEY,
    alert_type VARCHAR(50) NOT NULL,
    severity VARCHAR(20) NOT NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    facility_id VARCHAR(50),
    district VARCHAR(100),
    status VARCHAR(20) DEFAULT 'active',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    acknowledged_at TIMESTAMP WITH TIME ZONE,
    acknowledged_by VARCHAR(100),
    resolved_at TIMESTAMP WITH TIME ZONE
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_case_reports_facility ON epidemiology.case_reports(facility_id);
CREATE INDEX IF NOT EXISTS idx_case_reports_district ON epidemiology.case_reports(district);
CREATE INDEX IF NOT EXISTS idx_case_reports_date ON epidemiology.case_reports(date_reported);
CREATE INDEX IF NOT EXISTS idx_case_reports_disease ON epidemiology.case_reports(disease_code);

CREATE INDEX IF NOT EXISTS idx_vaccination_facility ON immunization.vaccination_records(facility_id);
CREATE INDEX IF NOT EXISTS idx_vaccination_district ON immunization.vaccination_records(district);
CREATE INDEX IF NOT EXISTS idx_vaccination_date ON immunization.vaccination_records(vaccination_date);
CREATE INDEX IF NOT EXISTS idx_vaccination_vaccine ON immunization.vaccination_records(vaccine_code);

CREATE INDEX IF NOT EXISTS idx_temperature_device ON cold_chain.temperature_logs(device_id);
CREATE INDEX IF NOT EXISTS idx_temperature_facility ON cold_chain.temperature_logs(facility_id);
CREATE INDEX IF NOT EXISTS idx_temperature_time ON cold_chain.temperature_logs(recorded_at);

CREATE INDEX IF NOT EXISTS idx_stock_facility ON inventory.stock_levels(facility_id);
CREATE INDEX IF NOT EXISTS idx_stock_commodity ON inventory.stock_levels(commodity_code);

CREATE INDEX IF NOT EXISTS idx_facilities_district ON facilities(district);
CREATE INDEX IF NOT EXISTS idx_facilities_location ON facilities USING GIST(location);

CREATE INDEX IF NOT EXISTS idx_alerts_type ON alerts(alert_type);
CREATE INDEX IF NOT EXISTS idx_alerts_facility ON alerts(facility_id);
CREATE INDEX IF NOT EXISTS idx_alerts_status ON alerts(status);

-- Convert temperature logs to hypertable for time-series data
SELECT create_hypertable('cold_chain.temperature_logs', 'recorded_at', if_not_exists => TRUE);

-- Create spatial index for facilities
CREATE INDEX IF NOT EXISTS idx_facilities_geom ON facilities USING GIST(location);

-- Insert sample data
INSERT INTO facilities (facility_id, facility_name, facility_type, district, region, latitude, longitude, location) VALUES
('F001', 'Kampala Central Hospital', 'Hospital', 'Kampala', 'Central', 0.3476, 32.5825, ST_SetSRID(ST_MakePoint(32.5825, 0.3476), 4326)),
('F002', 'Mulago National Referral Hospital', 'Hospital', 'Kampala', 'Central', 0.3476, 32.5825, ST_SetSRID(ST_MakePoint(32.5825, 0.3476), 4326)),
('F003', 'Jinja Regional Hospital', 'Hospital', 'Jinja', 'Eastern', 0.4244, 33.2042, ST_SetSRID(ST_MakePoint(33.2042, 0.4244), 4326)),
('F004', 'Mbarara Regional Hospital', 'Hospital', 'Mbarara', 'Western', -0.6072, 30.6595, ST_SetSRID(ST_MakePoint(30.6595, -0.6072), 4326)),
('F005', 'Gulu Regional Hospital', 'Hospital', 'Gulu', 'Northern', 2.7809, 32.2992, ST_SetSRID(ST_MakePoint(32.2992, 2.7809), 4326))
ON CONFLICT (facility_id) DO NOTHING;

-- Create a function to update timestamps
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create triggers for updated_at columns
CREATE TRIGGER update_case_reports_updated_at BEFORE UPDATE ON epidemiology.case_reports FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_vaccination_records_updated_at BEFORE UPDATE ON immunization.vaccination_records FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_facilities_updated_at BEFORE UPDATE ON facilities FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();