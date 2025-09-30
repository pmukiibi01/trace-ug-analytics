import React, { useState, useEffect } from 'react';
import { Row, Col, Card } from 'react-bootstrap';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, LineChart, Line } from 'recharts';
import api from '../services/api';

function Dashboard() {
  const [summary, setSummary] = useState(null);
  const [trends, setTrends] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    loadDashboardData();
  }, []);

  const loadDashboardData = async () => {
    try {
      setLoading(true);
      const [summaryResponse, trendsResponse] = await Promise.all([
        api.get('/api/v1/analytics/dashboard-summary'),
        api.get('/api/v1/analytics/trends?days=30')
      ]);
      
      setSummary(summaryResponse.data);
      setTrends(trendsResponse.data);
    } catch (err) {
      setError('Failed to load dashboard data');
      console.error('Dashboard error:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="loading-spinner">
        <div className="spinner-border text-primary" role="status">
          <span className="visually-hidden">Loading...</span>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="error-message">
        {error}
      </div>
    );
  }

  return (
    <div>
      <div className="page-header">
        <h1>Dashboard</h1>
        <p>Overview of TRACE-UG Analytics Platform</p>
      </div>

      {/* Summary Cards */}
      <Row className="mb-4">
        <Col md={3} className="mb-3">
          <Card className="stat-card success">
            <Card.Body>
              <div className="d-flex justify-content-between">
                <div>
                  <h6 className="card-title">Total Facilities</h6>
                  <h3 className="mb-0">{summary?.total_facilities || 0}</h3>
                </div>
                <div className="align-self-center">
                  <i className="fas fa-hospital fa-2x opacity-75"></i>
                </div>
              </div>
            </Card.Body>
          </Card>
        </Col>
        
        <Col md={3} className="mb-3">
          <Card className="stat-card warning">
            <Card.Body>
              <div className="d-flex justify-content-between">
                <div>
                  <h6 className="card-title">Active Alerts</h6>
                  <h3 className="mb-0">{summary?.active_alerts || 0}</h3>
                </div>
                <div className="align-self-center">
                  <i className="fas fa-exclamation-triangle fa-2x opacity-75"></i>
                </div>
              </div>
            </Card.Body>
          </Card>
        </Col>
        
        <Col md={3} className="mb-3">
          <Card className="stat-card info">
            <Card.Body>
              <div className="d-flex justify-content-between">
                <div>
                  <h6 className="card-title">Cases Today</h6>
                  <h3 className="mb-0">{summary?.total_cases_today || 0}</h3>
                </div>
                <div className="align-self-center">
                  <i className="fas fa-chart-line fa-2x opacity-75"></i>
                </div>
              </div>
            </Card.Body>
          </Card>
        </Col>
        
        <Col md={3} className="mb-3">
          <Card className="stat-card">
            <Card.Body>
              <div className="d-flex justify-content-between">
                <div>
                  <h6 className="card-title">Vaccinations Today</h6>
                  <h3 className="mb-0">{summary?.total_vaccinations_today || 0}</h3>
                </div>
                <div className="align-self-center">
                  <i className="fas fa-syringe fa-2x opacity-75"></i>
                </div>
              </div>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* Additional Metrics */}
      <Row className="mb-4">
        <Col md={6} className="mb-3">
          <Card className="stat-card success">
            <Card.Body>
              <div className="d-flex justify-content-between">
                <div>
                  <h6 className="card-title">Cold Chain Devices Online</h6>
                  <h3 className="mb-0">{summary?.cold_chain_devices_online || 0}</h3>
                </div>
                <div className="align-self-center">
                  <i className="fas fa-thermometer-half fa-2x opacity-75"></i>
                </div>
              </div>
            </Card.Body>
          </Card>
        </Col>
        
        <Col md={6} className="mb-3">
          <Card className="stat-card warning">
            <Card.Body>
              <div className="d-flex justify-content-between">
                <div>
                  <h6 className="card-title">Low Stock Items</h6>
                  <h3 className="mb-0">{summary?.low_stock_items || 0}</h3>
                </div>
                <div className="align-self-center">
                  <i className="fas fa-boxes fa-2x opacity-75"></i>
                </div>
              </div>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* Charts */}
      <Row>
        <Col lg={8} className="mb-4">
          <Card className="chart-container">
            <Card.Header>
              <h5>30-Day Trends</h5>
            </Card.Header>
            <Card.Body>
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={trends}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis 
                    dataKey="date" 
                    tickFormatter={(value) => new Date(value).toLocaleDateString()}
                  />
                  <YAxis />
                  <Tooltip 
                    labelFormatter={(value) => new Date(value).toLocaleDateString()}
                  />
                  <Line 
                    type="monotone" 
                    dataKey="cases" 
                    stroke="#8884d8" 
                    strokeWidth={2}
                    name="Cases"
                  />
                  <Line 
                    type="monotone" 
                    dataKey="vaccinations" 
                    stroke="#82ca9d" 
                    strokeWidth={2}
                    name="Vaccinations"
                  />
                  <Line 
                    type="monotone" 
                    dataKey="alerts" 
                    stroke="#ffc658" 
                    strokeWidth={2}
                    name="Alerts"
                  />
                </LineChart>
              </ResponsiveContainer>
            </Card.Body>
          </Card>
        </Col>
        
        <Col lg={4} className="mb-4">
          <Card className="chart-container">
            <Card.Header>
              <h5>Recent Activity</h5>
            </Card.Header>
            <Card.Body>
              <div className="text-center">
                <p className="text-muted mb-3">Last updated: {summary?.last_updated ? new Date(summary.last_updated).toLocaleString() : 'N/A'}</p>
                
                <div className="d-grid gap-2">
                  <button className="btn btn-outline-primary btn-sm">
                    View All Cases
                  </button>
                  <button className="btn btn-outline-success btn-sm">
                    View All Alerts
                  </button>
                  <button className="btn btn-outline-info btn-sm">
                    View Reports
                  </button>
                </div>
              </div>
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </div>
  );
}

export default Dashboard;