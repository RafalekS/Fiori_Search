"""
Data models for Fiori App Search application.
"""
from dataclasses import dataclass


@dataclass
class FioriApp:
    """Data class for Fiori application information"""
    app_name: str = ""
    app_id: str = ""
    frontend_version: str = ""
    backend_version: str = ""
    application_type: str = ""
    database: str = ""
    launcher_title: str = ""
    odata_services: str = ""
    intents: str = ""
    technical_catalog: str = ""
    business_catalog: str = ""
    business_role: str = ""
    business_group: str = ""
    business_group_description: str = ""
    page_info: str = ""
    space_info: str = ""
    form_factors: str = ""

    @property
    def display_name(self) -> str:
        """Return display name for list widget"""
        return self.app_name or f"App ID: {self.app_id or 'Unknown'}"
