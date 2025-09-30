import React, { useState, useEffect } from 'react';
import { Row, Col, Card, Table, Button, Badge } from 'react-bootstrap';
import api from '../services/api';

function Epidemiology() {
  const [caseReports, setCaseReports] = useState([]);
  const [diseaseSummary, setDiseaseSummary] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    loadEpidemiologyData();
  }, []);

  const loadEpidemiologyData = async () => {
    try {
      setLoading(true);
      const [casesResponse, summaryResponse] = await Promise.all([
        api.get('/api/v1/epidemiology/case-reports?limit=50'),
        api.get('/api/v1/epidemiology/disease-summary?days=30')
      ]);
      
      setCaseReports(casesResponse.data);
      setDiseaseSummary(summaryResponse.data);
    } catch (err) {
      setError('Failed to load epidemiology data');
      console.error('Epidemiology error:', err);
    } finally {
      setLoading(false);
    }
  };

  const getStatusBadge = (status) => {
    const variants = {
      'confirmed': 'success',
      'suspected': 'warning',
      'probable': 'info',
      'death': 'danger'
    };
    return <Badge bg={variants[status] || 'secondary'}>{status}</Badge>;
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
        <h1>Epidemiology</h1>
        <p>Disease surveillance and case reporting</p>
      </div>

      {/* Disease Summary */}
      <Row className="mb-4">
        <Col lg={12}>
          <Card className="table-container">
            <Card.Header>
              <h5>Disease Summary (Last 30 Days)</h5>
            </Card.Header>
            <Card.Body>
              <Table responsive>
                <thead>
                  <tr>
                    <th>Disease Code</th>
                    <th>Total Cases</th>
                    <th>Confirmed Cases</th>
                    <th>Deaths</th>
                    <th>Districts Affected</th>
                    <th>Last Reported</th>
                  </tr>
                </thead>
                <tbody>
                  {diseaseSummary.map((disease) => (
                    <tr key={disease.disease_code}>
                      <td>
                        <strong>{disease.disease_code}</strong>
                      </td>
                      <td>{disease.total_cases}</td>
                      <td>
                        <Badge bg="success">{disease.confirmed_cases}</Badge>
                      </td>
                      <td>
                        {disease.deaths > 0 && (
                          <Badge bg="danger">{disease.deaths}</Badge>
                        )}
                      </td>
                      <td>{disease.districts_affected}</td>
                      <td>
                        {disease.last_reported ? 
                          new Date(disease.last_reported).toLocaleDateString() : 
                          'N/A'
                        }
                      </td>
                    </tr>
                  ))}
                </tbody>
              </Table>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* Recent Case Reports */}
      <Row>
        <Col lg={12}>
          <Card className="table-container">
            <Card.Header>
              <div className="d-flex justify-content-between align-items-center">
                <h5>Recent Case Reports</h5>
                <Button variant="primary" size="sm">
                  Add New Case
                </Button>
              </div>
            </Card.Header>
            <Card.Body>
              <Table responsive>
                <thead>
                  <tr>
                    <th>Case ID</th>
                    <th>Facility</th>
                    <th>District</th>
                    <th>Disease</th>
                    <th>Status</th>
                    <th>Age/Gender</th>
                    <th>Date Reported</th>
                    <th>Lab Confirmed</th>
                    <th>Outcome</th>
                  </tr>
                </thead>
                <tbody>
                  {caseReports.map((report) => (
                    <tr key={report.id}>
                      <td>
                        <code>{report.case_id}</code>
                      </td>
                      <td>{report.facility_id}</td>
                      <td>{report.district}</td>
                      <td>
                        <Badge bg="info">{report.disease_code}</Badge>
                      </td>
                      <td>{getStatusBadge(report.case_status)}</td>
                      <td>
                        {report.age_group && report.gender ? 
                          `${report.age_group}/${report.gender}` : 
                          'N/A'
                        }
                      </td>
                      <td>
                        {new Date(report.date_reported).toLocaleDateString()}
                      </td>
                      <td>
                        {report.lab_confirmed ? 
                          <Badge bg="success">Yes</Badge> : 
                          <Badge bg="secondary">No</Badge>
                        }
                      </td>
                      <td>
                        {report.outcome && (
                          <Badge bg={report.outcome === 'death' ? 'danger' : 'info'}>
                            {report.outcome}
                          </Badge>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </Table>
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </div>
  );
}

export default Epidemiology;