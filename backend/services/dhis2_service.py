"""
DHIS2 Integration Service for TRACE-UG Analytics Platform
"""

import httpx
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime, date
import structlog
from config import settings

logger = structlog.get_logger()

class DHIS2Service:
    """Service for integrating with DHIS2 API"""
    
    def __init__(self):
        self.base_url = settings.dhis2_api_url
        self.username = settings.dhis2_username
        self.password = settings.dhis2_password
        self.session = None
    
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = httpx.AsyncClient(
            auth=(self.username, self.password),
            timeout=30.0
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.aclose()
    
    async def test_connection(self) -> bool:
        """Test connection to DHIS2"""
        try:
            async with httpx.AsyncClient(auth=(self.username, self.password)) as client:
                response = await client.get(f"{self.base_url}/me")
                if response.status_code == 200:
                    logger.info("DHIS2 connection successful")
                    return True
                else:
                    logger.error(f"DHIS2 connection failed: {response.status_code}")
                    return False
        except Exception as e:
            logger.error(f"DHIS2 connection error: {e}")
            return False
    
    async def get_organisations(self, level: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get organisation units from DHIS2"""
        try:
            params = {"paging": "false"}
            if level:
                params["level"] = level
            
            async with httpx.AsyncClient(auth=(self.username, self.password)) as client:
                response = await client.get(
                    f"{self.base_url}/organisationUnits",
                    params=params
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return data.get("organisationUnits", [])
                else:
                    logger.error(f"Failed to get organisations: {response.status_code}")
                    return []
        except Exception as e:
            logger.error(f"Error getting organisations: {e}")
            return []
    
    async def get_data_elements(self) -> List[Dict[str, Any]]:
        """Get data elements from DHIS2"""
        try:
            async with httpx.AsyncClient(auth=(self.username, self.password)) as client:
                response = await client.get(
                    f"{self.base_url}/dataElements",
                    params={"paging": "false"}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return data.get("dataElements", [])
                else:
                    logger.error(f"Failed to get data elements: {response.status_code}")
                    return []
        except Exception as e:
            logger.error(f"Error getting data elements: {e}")
            return []
    
    async def get_indicators(self) -> List[Dict[str, Any]]:
        """Get indicators from DHIS2"""
        try:
            async with httpx.AsyncClient(auth=(self.username, self.password)) as client:
                response = await client.get(
                    f"{self.base_url}/indicators",
                    params={"paging": "false"}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return data.get("indicators", [])
                else:
                    logger.error(f"Failed to get indicators: {response.status_code}")
                    return []
        except Exception as e:
            logger.error(f"Error getting indicators: {e}")
            return []
    
    async def get_analytics_data(
        self,
        dx: str,
        ou: str,
        pe: str,
        aggregation_type: str = "SUM"
    ) -> Dict[str, Any]:
        """Get analytics data from DHIS2"""
        try:
            params = {
                "dx": dx,
                "ou": ou,
                "pe": pe,
                "aggregationType": aggregation_type,
                "displayProperty": "NAME",
                "outputIdScheme": "UID"
            }
            
            async with httpx.AsyncClient(auth=(self.username, self.password)) as client:
                response = await client.get(
                    f"{self.base_url}/analytics",
                    params=params
                )
                
                if response.status_code == 200:
                    return response.json()
                else:
                    logger.error(f"Failed to get analytics data: {response.status_code}")
                    return {}
        except Exception as e:
            logger.error(f"Error getting analytics data: {e}")
            return {}
    
    async def post_data_values(self, data_values: List[Dict[str, Any]]) -> bool:
        """Post data values to DHIS2"""
        try:
            payload = {
                "dataValues": data_values
            }
            
            async with httpx.AsyncClient(auth=(self.username, self.password)) as client:
                response = await client.post(
                    f"{self.base_url}/dataValueSets",
                    json=payload
                )
                
                if response.status_code in [200, 201]:
                    logger.info(f"Successfully posted {len(data_values)} data values")
                    return True
                else:
                    logger.error(f"Failed to post data values: {response.status_code}")
                    logger.error(f"Response: {response.text}")
                    return False
        except Exception as e:
            logger.error(f"Error posting data values: {e}")
            return False
    
    async def sync_epidemiology_data(
        self,
        case_reports: List[Dict[str, Any]]
    ) -> bool:
        """Sync case reports to DHIS2"""
        try:
            data_values = []
            
            for case in case_reports:
                # Map case report to DHIS2 data values
                data_value = {
                    "dataElement": "CASE_REPORT_ID",  # This would be a real data element ID
                    "period": case["date_reported"].replace("-", ""),
                    "orgUnit": case["facility_id"],
                    "value": 1,
                    "categoryOptionCombo": "DEFAULT"
                }
                data_values.append(data_value)
            
            return await self.post_data_values(data_values)
        except Exception as e:
            logger.error(f"Error syncing epidemiology data: {e}")
            return False
    
    async def sync_immunization_data(
        self,
        vaccination_records: List[Dict[str, Any]]
    ) -> bool:
        """Sync vaccination records to DHIS2"""
        try:
            data_values = []
            
            for record in vaccination_records:
                # Map vaccination record to DHIS2 data values
                data_value = {
                    "dataElement": f"VACCINE_{record['vaccine_code']}",  # This would be a real data element ID
                    "period": record["vaccination_date"].replace("-", ""),
                    "orgUnit": record["facility_id"],
                    "value": 1,
                    "categoryOptionCombo": "DEFAULT"
                }
                data_values.append(data_value)
            
            return await self.post_data_values(data_values)
        except Exception as e:
            logger.error(f"Error syncing immunization data: {e}")
            return False
    
    async def get_periods(self, year: int) -> List[str]:
        """Get available periods for a given year"""
        try:
            periods = []
            
            # Generate monthly periods for the year
            for month in range(1, 13):
                periods.append(f"{year}{month:02d}")
            
            # Generate quarterly periods
            for quarter in range(1, 5):
                periods.append(f"{year}Q{quarter}")
            
            # Add yearly period
            periods.append(str(year))
            
            return periods
        except Exception as e:
            logger.error(f"Error getting periods: {e}")
            return []

# Global DHIS2 service instance
dhis2_service = DHIS2Service()