import React from 'react';
import { Row, Col, Card } from 'react-bootstrap';

function Facilities() {
  return (
    <div>
      <div className="page-header">
        <h1>Facilities Management</h1>
        <p>Healthcare facility information and metadata</p>
      </div>

      <Row>
        <Col lg={12}>
          <Card className="table-container">
            <Card.Header>
              <h5>Facilities Dashboard</h5>
            </Card.Header>
            <Card.Body>
              <p>Facilities module - To be implemented with facility management, location tracking, and contact information features.</p>
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </div>
  );
}

export default Facilities;