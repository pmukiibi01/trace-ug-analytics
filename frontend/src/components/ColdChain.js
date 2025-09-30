import React from 'react';
import { Row, Col, Card } from 'react-bootstrap';

function ColdChain() {
  return (
    <div>
      <div className="page-header">
        <h1>Cold Chain Monitoring</h1>
        <p>Temperature monitoring and device management</p>
      </div>

      <Row>
        <Col lg={12}>
          <Card className="table-container">
            <Card.Header>
              <h5>Cold Chain Dashboard</h5>
            </Card.Header>
            <Card.Body>
              <p>Cold chain module - To be implemented with temperature monitoring, device status, and alert management features.</p>
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </div>
  );
}

export default ColdChain;