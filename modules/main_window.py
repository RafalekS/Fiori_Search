"""
Main window controller for Fiori App Search application.
"""
import logging
import json
import csv
import re
import webbrowser
import xml.etree.ElementTree as ET
from typing import List, Optional
from urllib.parse import quote

from PyQt6.QtWidgets import (
    QMainWindow, QMessageBox, QFileDialog, QDialog,
    QVBoxLayout, QLabel, QProgressBar, QListWidgetItem
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QAction, QActionGroup
from PyQt6.uic import loadUi
import requests

from modules.models import FioriApp
from modules.api_client import FioriAPIClient
from modules.theme_manager import ThemeManager


logger = logging.getLogger(__name__)


class SearchWorker(QThread):
    """Worker thread for performing API searches"""
    finished = pyqtSignal(list)
    error = pyqtSignal(str)

    def __init__(self, api_client: FioriAPIClient, search_term: str):
        super().__init__()
        self.api_client = api_client
        self.search_term = search_term

    def run(self):
        """Execute the search in background thread"""
        try:
            apps = self.api_client.search_apps(self.search_term)
            self.finished.emit(apps)
        except requests.RequestException as e:
            self.error.emit(f"Network error: {str(e)}")
        except Exception as e:
            self.error.emit(f"Search failed: {str(e)}")


class DebugWorker(QThread):
    """Worker thread for fetching debug information"""
    finished = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, api_client: FioriAPIClient, search_term: str):
        super().__init__()
        self.api_client = api_client
        self.search_term = search_term

    def run(self):
        """Fetch and parse debug information"""
        try:
            xml_content = self.api_client.get_raw_response(self.search_term)
            debug_info = self._parse_debug_info(xml_content)
            self.finished.emit(debug_info)
        except Exception as e:
            self.error.emit(f"Failed to get debug info: {str(e)}")

    def _parse_debug_info(self, xml_content: str) -> str:
        """Parse XML and extract debug information"""
        try:
            root = ET.fromstring(xml_content)
        except ET.ParseError:
            return "Failed to parse XML response"

        namespaces = {
            'atom': 'http://www.w3.org/2005/Atom',
            'm': 'http://schemas.microsoft.com/ado/2007/08/dataservices/metadata',
            'd': 'http://schemas.microsoft.com/ado/2007/08/dataservices'
        }

        debug_info = f"Debug Information for search: '{self.search_term}'\n"
        debug_info += "=" * 60 + "\n\n"

        entries = root.findall('.//atom:entry', namespaces)
        debug_info += f"Found {len(entries)} entries in API response\n\n"

        for i, entry in enumerate(entries[:3]):  # Show first 3 entries
            properties = entry.find('.//m:properties', namespaces)
            if properties is None:
                continue

            debug_info += f"Entry {i+1}:\n"
            debug_info += "-" * 40 + "\n"

            # Get all field names and values
            for elem in properties.findall('.//d:*', namespaces):
                field_name = elem.tag.split('}')[-1]
                field_value = elem.text if elem.text else "(empty)"
                debug_info += f"{field_name}: {field_value}\n"

            debug_info += "\n"

        return debug_info


class LoadingDialog(QDialog):
    """Loading dialog for search operations"""

    def __init__(self, parent, message="Searching..."):
        super().__init__(parent)
        self.setWindowTitle("Loading")
        self.setModal(True)
        self.setFixedSize(300, 100)

        layout = QVBoxLayout()
        label = QLabel(message)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(label)

        self.progress = QProgressBar()
        self.progress.setMinimum(0)
        self.progress.setMaximum(0)  # Indeterminate mode
        layout.addWidget(self.progress)

        self.setLayout(layout)


class MainWindow(QMainWindow):
    """Main application window"""

    def __init__(self, config: dict, app=None):
        super().__init__()

        # Load configuration
        self.config = config
        self.max_search_length = config.get('max_search_length', 100)
        self.app = app  # QApplication instance for theme application

        # Initialize API client
        self.api_client = FioriAPIClient(
            base_url=config['api_base_url'],
            timeout=config.get('api_timeout', 30),
            cache_size=config.get('cache_size', 50)
        )

        # Initialize theme manager
        self.theme_manager = ThemeManager()

        # Application state
        self.current_apps: List[FioriApp] = []
        self.selected_app: Optional[FioriApp] = None
        self.search_worker: Optional[SearchWorker] = None
        self.debug_worker: Optional[DebugWorker] = None
        self.loading_dialog: Optional[LoadingDialog] = None

        # Load UI from .ui file
        loadUi('config/ui/main_window.ui', self)

        # Setup UI connections
        self._setup_connections()

        # Setup theme menu
        self._setup_theme_menu()

        # Apply theme from config
        default_theme = config.get('theme', 'Atom')
        if self.app and default_theme:
            self.theme_manager.apply_theme(self.app, default_theme)

        logger.info("Main window initialized")

    def _setup_connections(self):
        """Setup signal-slot connections"""
        # Button connections
        self.searchButton.clicked.connect(self.start_search)
        self.clearButton.clicked.connect(self.clear_results)
        self.exportButton.clicked.connect(self.export_results)
        self.debugButton.clicked.connect(self.show_debug_info)
        self.openWebButton.clicked.connect(self.open_fiori_library)

        # List widget connections
        self.appListWidget.itemClicked.connect(self.on_app_select)

        # Sort combo box
        self.sortComboBox.currentTextChanged.connect(self.sort_results)

        # Keyboard shortcuts
        self.searchLineEdit.returnPressed.connect(self.start_search)

    def _setup_theme_menu(self):
        """Setup theme selection menu"""
        if not hasattr(self, 'menuThemes'):
            logger.warning("Theme menu not found in UI")
            return

        # Get all available themes
        theme_names = self.theme_manager.get_theme_names()

        # Create action group for radio button behavior
        self.theme_action_group = QActionGroup(self)
        self.theme_action_group.setExclusive(True)

        # Current theme from config
        current_theme = self.config.get('theme', 'Atom')

        # Add theme actions
        for theme_name in theme_names:
            action = QAction(theme_name, self)
            action.setCheckable(True)

            # Check current theme
            if theme_name == current_theme:
                action.setChecked(True)

            # Connect to theme change handler
            action.triggered.connect(lambda checked, name=theme_name: self.change_theme(name))

            # Add to menu and action group
            self.menuThemes.addAction(action)
            self.theme_action_group.addAction(action)

        logger.info(f"Added {len(theme_names)} themes to menu")

    def change_theme(self, theme_name: str):
        """
        Change application theme and save to config file.

        Args:
            theme_name: Name of theme to apply
        """
        if self.app:
            self.theme_manager.apply_theme(self.app, theme_name)
            self.config['theme'] = theme_name

            # Save theme preference to config file
            self._save_theme_to_config(theme_name)

            logger.info(f"Changed theme to: {theme_name}")

    def _save_theme_to_config(self, theme_name: str):
        """
        Save selected theme to config.json file.

        Args:
            theme_name: Name of theme to save
        """
        try:
            config_path = 'config/config.json'

            # Read current config
            with open(config_path, 'r', encoding='utf-8') as f:
                config_data = json.load(f)

            # Update theme
            config_data['theme'] = theme_name

            # Write back to file
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, indent=2, ensure_ascii=False)

            logger.info(f"Saved theme '{theme_name}' to config file")

        except Exception as e:
            logger.error(f"Failed to save theme to config: {e}")

    def validate_input(self, search_term: str) -> bool:
        """
        Validate search input.

        Args:
            search_term: User input to validate

        Returns:
            True if valid, False otherwise
        """
        if not search_term.strip():
            self.show_error("Please enter a search term")
            return False

        if len(search_term) > self.max_search_length:
            self.show_error(f"Search term too long (max {self.max_search_length} characters)")
            return False

        # Basic sanitization
        if re.search(r'[<>"\'&]', search_term):
            self.show_error("Search term contains invalid characters")
            return False

        return True

    def start_search(self):
        """Start the search operation"""
        search_term = self.searchLineEdit.text().strip()

        if not self.validate_input(search_term):
            return

        # Disable search button
        self.searchButton.setEnabled(False)
        self.clear_results(keep_status=True)

        # Show loading dialog
        self.loading_dialog = LoadingDialog(self, "Searching Fiori Apps...")
        self.loading_dialog.show()

        # Start search in background thread
        self.search_worker = SearchWorker(self.api_client, search_term)
        self.search_worker.finished.connect(self._handle_search_success)
        self.search_worker.error.connect(self._handle_search_error)
        self.search_worker.start()

    def _handle_search_success(self, apps: List[FioriApp]):
        """Handle successful search results"""
        self._close_loading_dialog()

        self.current_apps = apps

        if apps:
            # Populate list widget
            self._populate_list_widget()

            # Apply current sort
            self.sort_results(self.sortComboBox.currentText())

            self.statusLabel.setText(f"Found {len(apps)} application(s). Select one for details.")
            self.exportButton.setEnabled(True)
        else:
            self.statusLabel.setText("No applications found matching your search criteria.")

        self.searchButton.setEnabled(True)

    def _handle_search_error(self, error_msg: str):
        """Handle search errors"""
        self._close_loading_dialog()
        self.show_error(error_msg)
        self.searchButton.setEnabled(True)

    def _close_loading_dialog(self):
        """Close loading dialog if open"""
        if self.loading_dialog:
            self.loading_dialog.close()
            self.loading_dialog = None

    def _populate_list_widget(self):
        """Populate the list widget with current apps"""
        self.appListWidget.clear()
        for app in self.current_apps:
            item = QListWidgetItem(app.display_name)
            item.setData(Qt.ItemDataRole.UserRole, app)
            self.appListWidget.addItem(item)

    def sort_results(self, sort_key: str):
        """Sort the search results"""
        if not self.current_apps:
            return

        if sort_key == "name":
            self.current_apps.sort(key=lambda x: x.app_name.lower())
        elif sort_key == "app_id":
            self.current_apps.sort(key=lambda x: x.app_id.lower())
        elif sort_key == "type":
            self.current_apps.sort(key=lambda x: x.application_type.lower())

        # Refresh list widget
        current_selection = self.appListWidget.currentRow()
        self._populate_list_widget()
        if current_selection >= 0:
            self.appListWidget.setCurrentRow(current_selection)

    def on_app_select(self, item: QListWidgetItem):
        """Handle application selection"""
        app = item.data(Qt.ItemDataRole.UserRole)
        if app:
            self.selected_app = app
            self._update_details(app)

    def _update_details(self, app: FioriApp):
        """Update details panel with selected app information"""
        # Update basic fields
        self.appNameEdit.setText(app.app_name or "N/A")
        self.appIdEdit.setText(app.app_id or "N/A")
        self.appTypeEdit.setText(app.application_type or "N/A")
        self.odataEdit.setText(app.odata_services or "N/A")
        self.frontendVersionEdit.setText(app.frontend_version or "N/A")
        self.backendVersionEdit.setText(app.backend_version or "N/A")
        self.databaseEdit.setText(app.database or "N/A")
        self.launcherTitleEdit.setText(app.launcher_title or "N/A")

        # Update structured sections
        self._update_technical_catalog(app.technical_catalog)
        self._update_business_catalog(app.business_catalog)
        self._update_business_group(app.business_group, app.business_group_description)
        self._update_page_info(app.page_info)
        self._update_space_info(app.space_info)
        self._update_additional_info(app)

    def _parse_combined_field(self, combined_text: str) -> list:
        """
        Parse SAP combined field format into structured data.

        Args:
            combined_text: SAP combined field string

        Returns:
            List of dicts with 'id' and 'description' keys
        """
        if not combined_text:
            return []

        items = []
        # Split by ' * ' which is the separator in combined fields
        parts = combined_text.split(' * ')

        for part in parts:
            part = part.strip()
            if part.startswith('$') and part.endswith('$'):
                # Remove $ delimiters
                clean_part = part[1:-1]

                # Check if it contains double $ which indicates ID$$Description format
                if '$$' in clean_part:
                    id_part, desc_part = clean_part.split('$$', 1)
                    items.append({'id': id_part, 'description': desc_part})
                else:
                    items.append({'id': clean_part, 'description': clean_part})

        return items

    def _update_technical_catalog(self, tech_catalog_data: str):
        """Update technical catalog section"""
        self.technicalCatalogText.clear()

        if tech_catalog_data:
            catalogs = self._parse_combined_field(tech_catalog_data)
            content = ""
            for catalog in catalogs:
                id_val = catalog.get('id', 'N/A')
                desc_val = catalog.get('description', 'N/A')
                content += f"{id_val}: {desc_val}\n"

            self.technicalCatalogText.setPlainText(content)

    def _update_business_catalog(self, business_catalog_data: str):
        """Update business catalog section"""
        self.businessCatalogText.clear()

        if business_catalog_data:
            catalogs = self._parse_combined_field(business_catalog_data)
            content = ""
            for catalog in catalogs:
                id_val = catalog.get('id', 'N/A')
                desc_val = catalog.get('description', 'N/A')
                content += f"{id_val}: {desc_val}\n"

            self.businessCatalogText.setPlainText(content)

    def _update_business_group(self, group_data: str, group_description: str):
        """Update business group section"""
        self.businessGroupText.clear()

        if group_data:
            groups = self._parse_combined_field(group_data)
            descriptions = self._parse_combined_field(group_description)

            content = ""
            for i, group in enumerate(groups):
                id_val = group.get('id', 'N/A')
                desc = descriptions[i] if i < len(descriptions) else {}
                desc_val = desc.get('id', 'N/A')
                content += f"{id_val}: {desc_val}\n"

            self.businessGroupText.setPlainText(content)

    def _update_page_info(self, page_data: str):
        """Update page information section"""
        self.pageText.clear()

        if page_data:
            pages = self._parse_combined_field(page_data)
            content = ""
            for page in pages:
                id_val = page.get('id', 'N/A')
                desc_val = page.get('description', 'N/A')
                content += f"{id_val}: {desc_val}\n"

            self.pageText.setPlainText(content)

    def _update_space_info(self, space_data: str):
        """Update space information section"""
        self.spaceText.clear()

        if space_data:
            spaces = self._parse_combined_field(space_data)
            content = ""
            for space in spaces:
                id_val = space.get('id', 'N/A')
                desc_val = space.get('description', 'N/A')
                content += f"{id_val}: {desc_val}\n"

            self.spaceText.setPlainText(content)

    def _update_additional_info(self, app: FioriApp):
        """Update additional information section with remaining fields"""
        additional_info = []
        additional_fields = [
            ("Intents", app.intents),
            ("Business Role", app.business_role),
            ("Form Factors", app.form_factors)
        ]

        for label, value in additional_fields:
            if value:
                # Clean up the value by removing $ delimiters for better readability
                clean_value = value.replace('$', '') if value else ""
                additional_info.append(f"{label}: {clean_value}")

        self.additionalInfoText.setPlainText("\n\n".join(additional_info))

    def clear_results(self, keep_status: bool = False):
        """Clear search results and details"""
        self.appListWidget.clear()
        self.current_apps.clear()
        self.selected_app = None
        self.exportButton.setEnabled(False)

        # Clear detail fields
        for widget in [self.appNameEdit, self.appIdEdit, self.appTypeEdit, self.odataEdit,
                      self.frontendVersionEdit, self.backendVersionEdit, self.databaseEdit,
                      self.launcherTitleEdit]:
            widget.clear()

        # Clear text areas
        for widget in [self.technicalCatalogText, self.businessCatalogText,
                      self.businessGroupText, self.pageText, self.spaceText,
                      self.additionalInfoText]:
            widget.clear()

        if not keep_status:
            self.statusLabel.setText("Enter a search term and click Search to begin")

    def export_results(self):
        """Export search results to file"""
        if not self.current_apps:
            self.show_error("No results to export")
            return

        file_path, selected_filter = QFileDialog.getSaveFileName(
            self,
            "Export Search Results",
            "",
            "CSV files (*.csv);;JSON files (*.json);;All files (*.*)"
        )

        if not file_path:
            return

        try:
            if file_path.endswith('.json') or 'JSON' in selected_filter:
                self._export_to_json(file_path)
            else:
                self._export_to_csv(file_path)

            self.show_info(f"Results exported successfully to {file_path}")

        except Exception as e:
            self.show_error(f"Export failed: {str(e)}")

    def _export_to_csv(self, file_path: str):
        """Export results to CSV file"""
        with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = [
                'App Name', 'App ID', 'Application Type', 'OData Services',
                'Frontend Version', 'Backend Version', 'Database',
                'Launcher Title', 'Intents', 'Technical Catalog',
                'Business Catalog', 'Business Role', 'Business Group',
                'Page Info', 'Space Info', 'Form Factors'
            ]

            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()

            for app in self.current_apps:
                writer.writerow({
                    'App Name': app.app_name,
                    'App ID': app.app_id,
                    'Application Type': app.application_type,
                    'OData Services': app.odata_services,
                    'Frontend Version': app.frontend_version,
                    'Backend Version': app.backend_version,
                    'Database': app.database,
                    'Launcher Title': app.launcher_title,
                    'Intents': app.intents,
                    'Technical Catalog': app.technical_catalog,
                    'Business Catalog': app.business_catalog,
                    'Business Role': app.business_role,
                    'Business Group': app.business_group,
                    'Page Info': app.page_info,
                    'Space Info': app.space_info,
                    'Form Factors': app.form_factors
                })

    def _export_to_json(self, file_path: str):
        """Export results to JSON file"""
        data = []
        for app in self.current_apps:
            data.append({
                'app_name': app.app_name,
                'app_id': app.app_id,
                'application_type': app.application_type,
                'odata_services': app.odata_services,
                'frontend_version': app.frontend_version,
                'backend_version': app.backend_version,
                'database': app.database,
                'launcher_title': app.launcher_title,
                'intents': app.intents,
                'technical_catalog': app.technical_catalog,
                'business_catalog': app.business_catalog,
                'business_role': app.business_role,
                'business_group': app.business_group,
                'page_info': app.page_info,
                'space_info': app.space_info,
                'form_factors': app.form_factors
            })

        with open(file_path, 'w', encoding='utf-8') as jsonfile:
            json.dump(data, jsonfile, indent=2, ensure_ascii=False)

    def show_debug_info(self):
        """Show debug information about API fields"""
        if not self.current_apps:
            self.show_error("No search results available. Please search for an app first.")
            return

        search_term = self.searchLineEdit.text().strip()
        if not search_term:
            return

        # Create debug dialog
        debug_dialog = QDialog(self)
        debug_dialog.setWindowTitle("API Debug Information")
        debug_dialog.resize(800, 600)

        layout = QVBoxLayout()
        from PyQt6.QtWidgets import QTextEdit
        text_widget = QTextEdit()
        text_widget.setReadOnly(True)
        layout.addWidget(text_widget)
        debug_dialog.setLayout(layout)

        # Show dialog
        debug_dialog.show()

        # Start debug worker
        self.debug_worker = DebugWorker(self.api_client, search_term)
        self.debug_worker.finished.connect(lambda info: text_widget.setPlainText(info))
        self.debug_worker.error.connect(lambda err: text_widget.setPlainText(err))
        self.debug_worker.start()

    def open_fiori_library(self):
        """Open Fiori Library website"""
        search_term = self.searchLineEdit.text().strip()

        if search_term:
            if self.selected_app and self.selected_app.app_id:
                # Use specific app ID if available
                url = f"{self.config['api_base_url']}/sap/fix/externalViewer/#/detail/Apps('{self.selected_app.app_id}')"
            else:
                # Use search term
                url = f"{self.config['api_base_url']}/sap/fix/externalViewer/#/search/{quote(search_term)}"

            webbrowser.open(url)
        else:
            self.show_error("Please enter a search term or select an application")

    def show_error(self, message: str):
        """Show error message"""
        self.statusLabel.setText(f"Error: {message}")
        QMessageBox.critical(self, "Error", message)
        logger.error(message)

    def show_info(self, message: str):
        """Show info message"""
        self.statusLabel.setText(message)
        QMessageBox.information(self, "Information", message)
        logger.info(message)
