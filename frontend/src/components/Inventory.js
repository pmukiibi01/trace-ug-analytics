import React from 'react';
import { Row, Col, Card } from 'react-bootstrap';

function Inventory() {
  return (
    <div>
      <div className="page-header">
        <h1>Inventory Management</h1>
        <p>Stock levels and supply chain monitoring</p>
      </div>

      <Row>
        <Col lg={12}>
          <Card className="table-container">
            <Card.Header>
              <h5>Inventory Dashboard</h5>
            </Card.Header>
            <Card.Body>
              <p>Inventory module - To be implemented with stock level tracking, low stock alerts, and supply chain management features.</p>
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </div>
  );
}

export default Inventory;