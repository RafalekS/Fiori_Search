"""
API client for communicating with SAP Fiori Apps Library.
"""
import logging
from typing import List, Dict
import requests
import xml.etree.ElementTree as ET
from urllib.parse import quote

from modules.models import FioriApp


logger = logging.getLogger(__name__)


class FioriAPIClient:
    """Handles API communication with Fiori Apps Library"""

    def __init__(self, base_url: str, timeout: int = 30, cache_size: int = 50):
        """
        Initialize the API client.

        Args:
            base_url: Base URL for the Fiori Apps Library API
            timeout: Request timeout in seconds
            cache_size: Maximum number of cached search results
        """
        self.base_url = base_url
        self.timeout = timeout
        self.cache_size = cache_size

        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.cache: Dict[str, List[FioriApp]] = {}

    def search_apps(self, search_term: str) -> List[FioriApp]:
        """
        Search for Fiori apps by term.

        Args:
            search_term: Search term to query

        Returns:
            List of FioriApp objects matching the search

        Raises:
            requests.RequestException: On network errors
            ET.ParseError: On XML parsing errors
        """
        # Check cache first
        if search_term in self.cache:
            logger.info(f"Returning cached results for: {search_term}")
            return self.cache[search_term]

        url = f"{self.base_url}/sap/fix/externalViewer/services/SingleApp.xsodata/InputFilterParam(InpFilterValue='{quote(search_term)}')/Results"

        try:
            logger.info(f"Searching for: {search_term}")
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()

            apps = self._parse_xml_response(response.content)

            # Cache results (limit cache size)
            if len(self.cache) >= self.cache_size:
                oldest_key = next(iter(self.cache))
                del self.cache[oldest_key]

            self.cache[search_term] = apps
            logger.info(f"Found {len(apps)} apps for search term: {search_term}")
            return apps

        except requests.RequestException as e:
            logger.error(f"Network error: {e}")
            raise
        except ET.ParseError as e:
            logger.error(f"XML parsing error: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            raise

    def _parse_xml_response(self, xml_content: bytes) -> List[FioriApp]:
        """
        Parse XML response into FioriApp objects.

        Args:
            xml_content: Raw XML content from API

        Returns:
            List of FioriApp objects
        """
        try:
            root = ET.fromstring(xml_content)
        except ET.ParseError:
            logger.error("Failed to parse XML response")
            return []

        namespaces = {
            'atom': 'http://www.w3.org/2005/Atom',
            'm': 'http://schemas.microsoft.com/ado/2007/08/dataservices/metadata',
            'd': 'http://schemas.microsoft.com/ado/2007/08/dataservices'
        }

        apps = []
        for entry in root.findall('.//atom:entry', namespaces):
            properties = entry.find('.//m:properties', namespaces)
            if properties is None:
                continue

            app = FioriApp(
                app_name=self._get_xml_text(properties, 'd:AppName', namespaces),
                app_id=self._get_xml_text(properties, 'd:appId', namespaces),
                frontend_version=self._get_xml_text(properties, 'd:PVFrontend', namespaces),
                backend_version=self._get_xml_text(properties, 'd:PVBackend', namespaces),
                application_type=self._get_xml_text(properties, 'd:ApplicationType', namespaces),
                database=self._get_xml_text(properties, 'd:Database', namespaces),
                launcher_title=self._get_xml_text(properties, 'd:AppLauncherTitleCombined', namespaces),
                odata_services=self._extract_odata_services(properties, namespaces),
                intents=self._get_xml_text(properties, 'd:IntentsCombined', namespaces),
                technical_catalog=self._get_xml_text(properties, 'd:TechnicalCatalogNameCombined', namespaces),
                business_catalog=self._get_xml_text(properties, 'd:BusinessCatalogNameCombined', namespaces),
                business_role=self._get_xml_text(properties, 'd:BusinessRoleNameCombined', namespaces),
                business_group=self._get_xml_text(properties, 'd:BusinessGroupNameCombined', namespaces),
                business_group_description=self._get_xml_text(properties, 'd:BusinessGroupDescriptionCombined', namespaces),
                page_info=self._get_xml_text(properties, 'd:PageNameDescriptionCombined', namespaces),
                space_info=self._get_xml_text(properties, 'd:SpaceNameDescriptionCombined', namespaces),
                form_factors=self._get_xml_text(properties, 'd:FormFactors', namespaces)
            )

            if app.app_name or app.app_id:  # Only add if we have meaningful data
                apps.append(app)

        return apps

    def _extract_odata_services(self, properties, namespaces: dict) -> str:
        """
        Extract OData services and return the primary service name.

        Args:
            properties: XML properties element
            namespaces: XML namespaces dict

        Returns:
            Primary OData service name
        """
        combined_services = self._get_xml_text(properties, 'd:ODataServicesCombined', namespaces)
        if combined_services:
            # Remove $ delimiters and get the first non-empty service
            clean_services = combined_services.replace('$', '')
            services = [s.strip() for s in clean_services.split(',') if s.strip()]
            return services[0] if services else ""
        return ""

    def _get_xml_text(self, properties, path: str, namespaces: dict) -> str:
        """
        Safely extract text from XML element.

        Args:
            properties: XML properties element
            path: XPath to element
            namespaces: XML namespaces dict

        Returns:
            Text content or empty string
        """
        element = properties.find(path, namespaces)
        return element.text.strip() if element is not None and element.text else ""

    def get_raw_response(self, search_term: str) -> str:
        """
        Get raw XML response for debugging.

        Args:
            search_term: Search term to query

        Returns:
            Raw XML response as string
        """
        url = f"{self.base_url}/sap/fix/externalViewer/services/SingleApp.xsodata/InputFilterParam(InpFilterValue='{quote(search_term)}')/Results"

        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            return response.text
        except Exception as e:
            logger.error(f"Failed to get raw response: {e}")
            raise
