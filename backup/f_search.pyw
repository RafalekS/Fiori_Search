import customtkinter as ctk
from CTkListbox import CTkListbox
import requests
import xml.etree.ElementTree as ET
import threading
import webbrowser
import json
import csv
from tkinter import filedialog, messagebox
import logging
from typing import List, Dict, Optional
from dataclasses import dataclass
import re
from urllib.parse import quote

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Constants
class Config:
    WINDOW_TITLE = "Fiori App Search"
    WINDOW_SIZE = "1400x800"
    API_BASE_URL = "https://fioriappslibrary.hana.ondemand.com"
    API_TIMEOUT = 30
    MAX_SEARCH_LENGTH = 100
    CACHE_SIZE = 50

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
        return self.app_name or f"App ID: {self.app_id or 'Unknown'}"

class FioriAPIClient:
    """Handles API communication with Fiori Apps Library"""
    
    def __init__(self):

        # Set theme and appearance
        try:
            ctk.set_default_color_theme("themes\rafs3.json")
        except:
            ctk.set_default_color_theme("blue")  # Fallback to default theme
        
        # ctk.set_appearance_mode("dark")
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.cache: Dict[str, List[FioriApp]] = {}

    def search_apps(self, search_term: str) -> List[FioriApp]:
        """Search for Fiori apps by term"""
        # Check cache first
        if search_term in self.cache:
            logger.info(f"Returning cached results for: {search_term}")
            return self.cache[search_term]

        url = f"{Config.API_BASE_URL}/sap/fix/externalViewer/services/SingleApp.xsodata/InputFilterParam(InpFilterValue='{quote(search_term)}')/Results"
        
        try:
            logger.info(f"Searching for: {search_term}")
            response = self.session.get(url, timeout=Config.API_TIMEOUT)
            response.raise_for_status()
            
            apps = self._parse_xml_response(response.content)
            
            # Cache results (limit cache size)
            if len(self.cache) >= Config.CACHE_SIZE:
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
        """Parse XML response into FioriApp objects"""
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
        """Extract OData services and return the primary service name"""
        combined_services = self._get_xml_text(properties, 'd:ODataServicesCombined', namespaces)
        if combined_services:
            # Remove $ delimiters and get the first non-empty service
            clean_services = combined_services.replace('$', '')
            services = [s.strip() for s in clean_services.split(',') if s.strip()]
            return services[0] if services else ""
        return ""

    def _get_xml_text(self, properties, path: str, namespaces: dict) -> str:
        """Safely extract text from XML element"""
        element = properties.find(path, namespaces)
        return element.text.strip() if element is not None and element.text else ""

class LoadingDialog(ctk.CTkToplevel):
    """Loading dialog for search operations"""
    
    def __init__(self, parent, message="Searching..."):
        super().__init__(parent)
        self.title("Loading")
        self.geometry("300x100")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        
        # Center on parent
        self.geometry(f"+{parent.winfo_x() + 50}+{parent.winfo_y() + 50}")
        
        label = ctk.CTkLabel(self, text=message, font=ctk.CTkFont(size=14))
        label.pack(pady=30)
        
        self.progress = ctk.CTkProgressBar(self, mode="indeterminate")
        self.progress.pack(pady=(0, 20), padx=20, fill="x")
        self.progress.start()

    def close(self):
        self.progress.stop()
        self.destroy()

class FioriAppSearchGUI(ctk.CTk):
    """Main GUI application for Fiori App Search"""
    
    def __init__(self):
        super().__init__()
        
        self.title(Config.WINDOW_TITLE)
        self.geometry(Config.WINDOW_SIZE)
        
        # Initialize API client
        self.api_client = FioriAPIClient()
        self.current_apps: List[FioriApp] = []
        self.selected_app: Optional[FioriApp] = None
        self.loading_dialog: Optional[LoadingDialog] = None
        
        self._setup_ui()
        self._bind_events()
        
        logger.info("Fiori App Search GUI initialized")

    def _setup_ui(self):
        """Setup the user interface"""
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Main frame
        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(3, weight=1)

        self._create_search_section()
        self._create_button_section()
        self._create_status_section()
        self._create_results_section()

    def _create_search_section(self):
        """Create search input section"""
        self.entry_frame = ctk.CTkFrame(self.main_frame)
        self.entry_frame.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="ew")
        self.entry_frame.grid_columnconfigure(0, weight=1)

        self.entry_label = ctk.CTkLabel(
            self.entry_frame, 
            text="Enter application name, transaction code, or Fiori ID:",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.entry_label.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="w")

        self.entry = ctk.CTkEntry(
            self.entry_frame, 
            width=300, 
            placeholder_text="e.g., Purchase Order, MM01, F0001...",
            font=ctk.CTkFont(size=12)
        )
        self.entry.grid(row=1, column=0, padx=20, pady=(0, 20), sticky="ew")

    def _create_button_section(self):
        """Create button section"""
        self.button_frame = ctk.CTkFrame(self.main_frame)
        self.button_frame.grid(row=1, column=0, padx=20, pady=(0, 10), sticky="ew")
        self.button_frame.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)

        self.search_button = ctk.CTkButton(
            self.button_frame, 
            text="🔍 Search", 
            command=self.start_search,
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.search_button.grid(row=0, column=0, padx=(20, 5), pady=10, sticky="ew")

        self.clear_button = ctk.CTkButton(
            self.button_frame, 
            text="🗑️ Clear", 
            command=self.clear_results,
            fg_color="gray",
            hover_color="darkgray"
        )
        self.clear_button.grid(row=0, column=1, padx=5, pady=10, sticky="ew")

        self.export_button = ctk.CTkButton(
            self.button_frame, 
            text="📁 Export", 
            command=self.export_results,
            state="disabled"
        )
        self.export_button.grid(row=0, column=2, padx=5, pady=10, sticky="ew")

        self.debug_button = ctk.CTkButton(
            self.button_frame, 
            text="🔍 Debug API", 
            command=self.show_debug_info,
            fg_color="orange",
            hover_color="darkorange"
        )
        self.debug_button.grid(row=0, column=3, padx=5, pady=10, sticky="ew")

        self.open_website_button = ctk.CTkButton(
            self.button_frame, 
            text="🌐 Open in Fiori Library", 
            command=self.open_fiori_library
        )
        self.open_website_button.grid(row=0, column=4, padx=(5, 20), pady=10, sticky="ew")

    def _create_status_section(self):
        """Create status label section"""
        self.status_label = ctk.CTkLabel(
            self.main_frame, 
            text="Enter a search term and click Search to begin",
            font=ctk.CTkFont(size=11)
        )
        self.status_label.grid(row=2, column=0, padx=20, pady=5)

    def _create_results_section(self):
        """Create results display section"""
        self.result_container = ctk.CTkFrame(self.main_frame)
        self.result_container.grid(row=3, column=0, padx=20, pady=(5, 20), sticky="nsew")
        self.result_container.grid_columnconfigure(1, weight=1)
        self.result_container.grid_rowconfigure(0, weight=1)

        self._create_app_list()
        self._create_details_panel()

    def _create_app_list(self):
        """Create application list with sorting"""
        self.app_list_frame = ctk.CTkFrame(self.result_container)
        self.app_list_frame.grid(row=0, column=0, padx=(0, 10), pady=10, sticky="nsew")
        self.app_list_frame.grid_rowconfigure(2, weight=1)

        self.app_list_label = ctk.CTkLabel(
            self.app_list_frame, 
            text="Applications Found:",
            font=ctk.CTkFont(size=13, weight="bold")
        )
        self.app_list_label.grid(row=0, column=0, padx=10, pady=(10, 5), sticky="w")

        # Sort options
        sort_frame = ctk.CTkFrame(self.app_list_frame)
        sort_frame.grid(row=1, column=0, padx=10, pady=(0, 5), sticky="ew")
        
        sort_label = ctk.CTkLabel(sort_frame, text="Sort:", font=ctk.CTkFont(size=11))
        sort_label.pack(side="left", padx=(5, 5))
        
        self.sort_var = ctk.StringVar(value="name")
        self.sort_combo = ctk.CTkComboBox(
            sort_frame, 
            values=["name", "app_id", "type"],
            variable=self.sort_var,
            command=self.sort_results,
            width=100,
            font=ctk.CTkFont(size=11)
        )
        self.sort_combo.pack(side="left", padx=(0, 5))

        self.app_listbox = CTkListbox(self.app_list_frame, width=280, command=self.on_app_select)
        self.app_listbox.grid(row=2, column=0, padx=10, pady=(0, 10), sticky="nsew")

    def _create_details_panel(self):
        """Create compact details panel with scrollable frame"""
        self.details_frame = ctk.CTkScrollableFrame(self.result_container)
        self.details_frame.grid(row=0, column=1, padx=(10, 0), pady=10, sticky="nsew")
        self.details_frame.grid_columnconfigure((0, 1), weight=1)

        # Details header
        self.details_header = ctk.CTkLabel(
            self.details_frame,
            text="Application Details",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        self.details_header.grid(row=0, column=0, columnspan=2, padx=10, pady=(10, 15), sticky="w")

        self._create_compact_detail_fields()

    def _create_compact_detail_fields(self):
        """Create compact detail fields in a 2-column layout"""
        self.detail_fields = {}
        
        # Basic info fields - 2 columns layout
        basic_fields = [
            ("App Name", "app_name"),
            ("App ID", "app_id"),
            ("Application Type", "application_type"), 
            ("OData Services", "odata_services"),
            ("Frontend Version", "frontend_version"),
            ("Backend Version", "backend_version"),
            ("Database", "database"),
            ("App Launcher Title", "launcher_title")
        ]

        row = 1
        for i, (label, field) in enumerate(basic_fields):
            col = i % 2
            if i > 0 and col == 0:
                row += 1
                
            frame = ctk.CTkFrame(self.details_frame)
            frame.grid(row=row, column=col, padx=5, pady=3, sticky="ew")
            frame.grid_columnconfigure(1, weight=1)
            
            label_widget = ctk.CTkLabel(frame, text=f"{label}:", font=ctk.CTkFont(weight="bold", size=12))
            label_widget.grid(row=0, column=0, padx=(8, 3), pady=5, sticky="w")
            
            value_widget = ctk.CTkEntry(frame, state="readonly", height=28, font=ctk.CTkFont(size=12))
            value_widget.grid(row=0, column=1, padx=(3, 8), pady=5, sticky="ew")
            
            self.detail_fields[field] = value_widget

        # Structured data sections
        row += 2
        self._create_structured_sections(row)

    def _create_structured_sections(self, start_row):
        """Create sections for technical catalog, business catalog, etc."""
        
        # Technical Catalog and Business Catalog in same row
        catalogs_frame = ctk.CTkFrame(self.details_frame)
        catalogs_frame.grid(row=start_row, column=0, columnspan=2, padx=5, pady=5, sticky="ew")
        catalogs_frame.grid_columnconfigure((0, 1), weight=1)
        
        # Technical Catalog Section
        tech_frame = ctk.CTkFrame(catalogs_frame)
        tech_frame.grid(row=0, column=0, padx=(0, 5), pady=5, sticky="ew")
        tech_frame.grid_columnconfigure(0, weight=1)
        
        tech_label = ctk.CTkLabel(tech_frame, text="Technical Catalog(s)", font=ctk.CTkFont(weight="bold", size=13))
        tech_label.grid(row=0, column=0, padx=8, pady=(8, 3), sticky="w")
        
        self.technical_catalog_text = ctk.CTkTextbox(tech_frame, height=180, font=ctk.CTkFont(size=12))
        self.technical_catalog_text.grid(row=1, column=0, padx=8, pady=(0, 8), sticky="ew")

        # Business Catalog Section
        bus_frame = ctk.CTkFrame(catalogs_frame)
        bus_frame.grid(row=0, column=1, padx=(5, 0), pady=5, sticky="ew")
        bus_frame.grid_columnconfigure(0, weight=1)
        
        bus_label = ctk.CTkLabel(bus_frame, text="Business Catalog(s)", font=ctk.CTkFont(weight="bold", size=13))
        bus_label.grid(row=0, column=0, padx=8, pady=(8, 3), sticky="w")
        
        self.business_catalog_text = ctk.CTkTextbox(bus_frame, height=180, font=ctk.CTkFont(size=12))
        self.business_catalog_text.grid(row=1, column=0, padx=8, pady=(0, 8), sticky="ew")

        # Business Group and Page in same row
        group_page_frame = ctk.CTkFrame(self.details_frame)
        group_page_frame.grid(row=start_row+1, column=0, columnspan=2, padx=5, pady=5, sticky="ew")
        group_page_frame.grid_columnconfigure((0, 1), weight=1)

        # Business Group Section
        group_frame = ctk.CTkFrame(group_page_frame)
        group_frame.grid(row=0, column=0, padx=(0, 5), pady=5, sticky="ew")
        group_frame.grid_columnconfigure(0, weight=1)
        
        group_label = ctk.CTkLabel(group_frame, text="Business Group(s)", font=ctk.CTkFont(weight="bold", size=13))
        group_label.grid(row=0, column=0, padx=8, pady=(8, 3), sticky="w")
        
        self.business_group_text = ctk.CTkTextbox(group_frame, height=80, font=ctk.CTkFont(size=12))
        self.business_group_text.grid(row=1, column=0, padx=8, pady=(0, 8), sticky="ew")

        # Page Section
        page_frame = ctk.CTkFrame(group_page_frame)
        page_frame.grid(row=0, column=1, padx=(5, 0), pady=5, sticky="ew")
        page_frame.grid_columnconfigure(0, weight=1)
        
        page_label = ctk.CTkLabel(page_frame, text="Page(s)", font=ctk.CTkFont(weight="bold", size=13))
        page_label.grid(row=0, column=0, padx=8, pady=(8, 3), sticky="w")
        
        self.page_text = ctk.CTkTextbox(page_frame, height=80, font=ctk.CTkFont(size=12))
        self.page_text.grid(row=1, column=0, padx=8, pady=(0, 8), sticky="ew")

       # Space and Additional Info in same row
        space_additional_frame = ctk.CTkFrame(self.details_frame)
        space_additional_frame.grid(row=start_row+2, column=0, columnspan=2, padx=5, pady=5, sticky="ew")
        space_additional_frame.grid_columnconfigure((0, 1), weight=1)
        # Space Section
        space_frame = ctk.CTkFrame(space_additional_frame)
        space_frame.grid(row=0, column=0, padx=(0, 5), pady=5, sticky="ew")
        space_frame.grid_columnconfigure(0, weight=1)
        
        space_label = ctk.CTkLabel(space_frame, text="Space(s)", font=ctk.CTkFont(weight="bold", size=13))
        space_label.grid(row=0, column=0, padx=8, pady=(8, 3), sticky="w")
        
        self.space_text = ctk.CTkTextbox(space_frame, height=80, font=ctk.CTkFont(size=12))
        self.space_text.grid(row=1, column=0, padx=8, pady=(0, 8), sticky="ew")
        # Additional Information Section
        additional_frame = ctk.CTkFrame(space_additional_frame)
        additional_frame.grid(row=0, column=0, columnspan=2, padx=(0, 5), pady=5, sticky="ew")
        additional_frame.grid_columnconfigure(0, weight=1)
        
        additional_label = ctk.CTkLabel(additional_frame, text="Additional Information", font=ctk.CTkFont(weight="bold", size=13))
        additional_label.grid(row=0, column=0, padx=8, pady=(8, 3), sticky="w")
        
        self.additional_info_text = ctk.CTkTextbox(additional_frame, height=200, font=ctk.CTkFont(size=12))
        self.additional_info_text.grid(row=1, column=0, padx=8, columnspan=2, pady=(0, 8), sticky="ew")
               

    def _bind_events(self):
        """Bind keyboard and other events"""
        self.entry.bind("<Return>", lambda e: self.start_search())
        self.entry.bind("<Control-a>", lambda e: self.entry.select_range(0, "end"))
        self.bind("<Control-l>", lambda e: self.entry.focus())
        self.bind("<F5>", lambda e: self.start_search())
        self.bind("<Escape>", lambda e: self.clear_results())

    def validate_input(self, search_term: str) -> bool:
        """Validate search input"""
        if not search_term.strip():
            self.show_error("Please enter a search term")
            return False
        
        if len(search_term) > Config.MAX_SEARCH_LENGTH:
            self.show_error(f"Search term too long (max {Config.MAX_SEARCH_LENGTH} characters)")
            return False
        
        # Basic sanitization
        if re.search(r'[<>\"\'&]', search_term):
            self.show_error("Search term contains invalid characters")
            return False
        
        return True

    def start_search(self):
        """Start the search operation"""
        search_term = self.entry.get().strip()
        
        if not self.validate_input(search_term):
            return
        
        self.search_button.configure(state="disabled")
        self.clear_results(keep_status=True)
        
        # Show loading dialog
        self.loading_dialog = LoadingDialog(self, "Searching Fiori Apps...")
        
        # Start search in background thread
        threading.Thread(
            target=self._perform_search, 
            args=(search_term,), 
            daemon=True
        ).start()

    def _perform_search(self, search_term: str):
        """Perform the actual search operation"""
        try:
            self.current_apps = self.api_client.search_apps(search_term)
            
            # Update UI in main thread
            self.after(0, self._handle_search_success)
            
        except requests.RequestException as e:
            error_msg = f"Network error: {str(e)}"
            self.after(0, lambda: self._handle_search_error(error_msg))
        except Exception as e:
            error_msg = f"Search failed: {str(e)}"
            self.after(0, lambda: self._handle_search_error(error_msg))

    def _populate_listbox(self):
        """Safely populate the listbox with current apps"""
        try:
            self.app_listbox.delete("all")
            for app in self.current_apps:
                self.app_listbox.insert("end", app.display_name)
        except Exception as e:
            logger.error(f"Error populating listbox: {e}")

    def _handle_search_success(self):
        """Handle successful search results"""
        self._close_loading_dialog()
        
        if self.current_apps:
            # Populate listbox safely
            self._populate_listbox()
            
            # Apply current sort after a short delay to let listbox settle
            self.after(100, self.sort_results)
            
            self.status_label.configure(
                text=f"Found {len(self.current_apps)} application(s). Select one for details."
            )
            self.export_button.configure(state="normal")
        else:
            self.status_label.configure(text="No applications found matching your search criteria.")
        
        self.search_button.configure(state="normal")

    def _handle_search_error(self, error_msg: str):
        """Handle search errors"""
        self._close_loading_dialog()
        self.show_error(error_msg)
        self.search_button.configure(state="normal")

    def _close_loading_dialog(self):
        """Close loading dialog if open"""
        if self.loading_dialog:
            self.loading_dialog.close()
            self.loading_dialog = None

    def sort_results(self, value=None):
        """Sort the search results"""
        if not self.current_apps:
            return
            
        # Check if listbox still exists and is valid
        if not hasattr(self, 'app_listbox') or not self.app_listbox.winfo_exists():
            return
            
        sort_key = self.sort_var.get()
        
        if sort_key == "name":
            self.current_apps.sort(key=lambda x: x.app_name.lower())
        elif sort_key == "app_id":
            self.current_apps.sort(key=lambda x: x.app_id.lower())
        elif sort_key == "type":
            self.current_apps.sort(key=lambda x: x.application_type.lower())
        
        # Safely refresh the listbox by temporarily disconnecting events
        try:
            # Store current selection if any
            current_selection = None
            try:
                current_selection = self.app_listbox.get()
            except:
                pass
            
            # Clear and repopulate more safely
            self.app_listbox.delete("all")
            
            # Add items back
            for app in self.current_apps:
                self.app_listbox.insert("end", app.display_name)
            
            # Restore selection if it was there
            if current_selection:
                try:
                    for i, app in enumerate(self.current_apps):
                        if app.display_name == current_selection:
                            self.app_listbox.set(i)
                            break
                except:
                    pass
                    
        except Exception as e:
            logger.error(f"Error sorting results: {e}")
            # If sorting fails, just repopulate from scratch
            try:
                self._populate_listbox()
            except:
                logger.error("Failed to repopulate listbox after sort error")

    def on_app_select(self, selected_option: str):
        """Handle application selection"""
        for app in self.current_apps:
            if app.display_name == selected_option:
                self.selected_app = app
                self._update_details(app)
                break

    def _update_details(self, app: FioriApp):
        """Update details panel with selected app information"""
        # Update basic detail fields
        field_mapping = {
            'app_name': app.app_name,
            'app_id': app.app_id,
            'application_type': app.application_type,
            'odata_services': app.odata_services,
            'frontend_version': app.frontend_version,
            'backend_version': app.backend_version,
            'database': app.database,
            'launcher_title': app.launcher_title
        }
        
        for field_name, value in field_mapping.items():
            if field_name in self.detail_fields:
                widget = self.detail_fields[field_name]
                widget.configure(state="normal")
                widget.delete(0, "end")
                widget.insert(0, value or "N/A")
                widget.configure(state="readonly")

        # Update structured sections
        self._update_technical_catalog(app.technical_catalog)
        self._update_business_catalog(app.business_catalog)
        self._update_business_group(app.business_group, app.business_group_description)
        self._update_page_info(app.page_info)
        self._update_space_info(app.space_info)
        self._update_additional_info(app)

    def _parse_combined_field(self, combined_text: str) -> list:
        """Parse SAP combined field format into structured data"""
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
        self.technical_catalog_text.delete("1.0", "end")
        
        if tech_catalog_data:
            catalogs = self._parse_combined_field(tech_catalog_data)
            content = ""
            for catalog in catalogs:
                id_val = catalog.get('id', 'N/A')
                desc_val = catalog.get('description', 'N/A')
                content += f"{id_val}: {desc_val}\n"
            
            self.technical_catalog_text.insert("1.0", content)

    def _update_business_catalog(self, business_catalog_data: str):
        """Update business catalog section"""
        self.business_catalog_text.delete("1.0", "end")
        
        if business_catalog_data:
            catalogs = self._parse_combined_field(business_catalog_data)
            content = ""
            for catalog in catalogs:
                id_val = catalog.get('id', 'N/A')
                desc_val = catalog.get('description', 'N/A')
                content += f"{id_val}: {desc_val}\n"
            
            self.business_catalog_text.insert("1.0", content)

    def _update_business_group(self, group_data: str, group_description: str):
        """Update business group section"""
        self.business_group_text.delete("1.0", "end")
        
        if group_data:
            groups = self._parse_combined_field(group_data)
            descriptions = self._parse_combined_field(group_description)
            
            content = ""
            for i, group in enumerate(groups):
                id_val = group.get('id', 'N/A')
                desc = descriptions[i] if i < len(descriptions) else {}
                desc_val = desc.get('id', 'N/A')
                content += f"{id_val}: {desc_val}\n"
            
            self.business_group_text.insert("1.0", content)

    def _update_page_info(self, page_data: str):
        """Update page information section"""
        self.page_text.delete("1.0", "end")
        
        if page_data:
            pages = self._parse_combined_field(page_data)
            content = ""
            for page in pages:
                id_val = page.get('id', 'N/A')
                desc_val = page.get('description', 'N/A')
                content += f"{id_val}: {desc_val}\n"
            
            self.page_text.insert("1.0", content)

    def _update_space_info(self, space_data: str):
        """Update space information section"""
        self.space_text.delete("1.0", "end")
        
        if space_data:
            spaces = self._parse_combined_field(space_data)
            content = ""
            for space in spaces:
                id_val = space.get('id', 'N/A')
                desc_val = space.get('description', 'N/A')
                content += f"{id_val}: {desc_val}\n"
            
            self.space_text.insert("1.0", content)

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

        self.additional_info_text.delete("1.0", "end")
        self.additional_info_text.insert("1.0", "\n\n".join(additional_info))

    def clear_results(self, keep_status: bool = False):
        """Clear search results and details"""
        try:
            self.app_listbox.delete("all")
        except:
            pass
            
        self.current_apps.clear()
        self.selected_app = None
        self.export_button.configure(state="disabled")
        
        # Clear detail fields
        for widget in self.detail_fields.values():
            widget.configure(state="normal")
            widget.delete(0, "end")
            widget.configure(state="readonly")
        
        # Clear text areas
        for text_widget in [self.technical_catalog_text, self.business_catalog_text, 
                           self.business_group_text, self.page_text, self.space_text, 
                           self.additional_info_text]:
            text_widget.delete("1.0", "end")
        
        if not keep_status:
            self.status_label.configure(text="Enter a search term and click Search to begin")

    def export_results(self):
        """Export search results to file"""
        if not self.current_apps:
            self.show_error("No results to export")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("JSON files", "*.json"), ("All files", "*.*")],
            title="Export Search Results"
        )

        if not file_path:
            return

        try:
            if file_path.endswith('.json'):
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

        debug_window = ctk.CTkToplevel(self)
        debug_window.title("API Debug Information")
        debug_window.geometry("800x600")
        debug_window.transient(self)
        debug_window.grab_set()
        
        # Center on parent
        debug_window.geometry(f"+{self.winfo_x() + 100}+{self.winfo_y() + 100}")
        
        # Create scrollable text widget
        text_widget = ctk.CTkTextbox(debug_window)
        text_widget.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Get fresh API response for debug
        search_term = self.entry.get().strip()
        if search_term:
            threading.Thread(
                target=self._get_debug_info, 
                args=(text_widget, search_term), 
                daemon=True
            ).start()

    def _get_debug_info(self, text_widget, search_term: str):
        """Get and display debug information"""
        url = f"{Config.API_BASE_URL}/sap/fix/externalViewer/services/SingleApp.xsodata/InputFilterParam(InpFilterValue='{quote(search_term)}')/Results"
        
        try:
            response = self.api_client.session.get(url, timeout=Config.API_TIMEOUT)
            response.raise_for_status()
            
            # Parse XML to extract all field names
            root = ET.fromstring(response.content)
            namespaces = {
                'atom': 'http://www.w3.org/2005/Atom',
                'm': 'http://schemas.microsoft.com/ado/2007/08/dataservices/metadata',
                'd': 'http://schemas.microsoft.com/ado/2007/08/dataservices'
            }
            
            debug_info = f"Debug Information for search: '{search_term}'\n"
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
            
            # Update UI in main thread
            self.after(0, lambda: self._update_debug_text(text_widget, debug_info))
            
        except Exception as e:
            error_msg = f"Failed to get debug info: {str(e)}"
            self.after(0, lambda: self._update_debug_text(text_widget, error_msg))

    def _update_debug_text(self, text_widget, content: str):
        """Update debug text widget with content"""
        text_widget.delete("1.0", "end")
        text_widget.insert("1.0", content)

    def open_fiori_library(self):
        """Open Fiori Library website"""
        search_term = self.entry.get().strip()
        
        if search_term:
            if self.selected_app and self.selected_app.app_id:
                # Use specific app ID if available (F4864 style)
                url = f"{Config.API_BASE_URL}/sap/fix/externalViewer/#/detail/Apps('{self.selected_app.app_id}')"
            else:
                # Use search term
                url = f"{Config.API_BASE_URL}/sap/fix/externalViewer/#/search/{quote(search_term)}"
            
            webbrowser.open(url)
        else:
            self.show_error("Please enter a search term or select an application")

    def show_error(self, message: str):
        """Show error message"""
        self.status_label.configure(text=f"Error: {message}")
        logger.error(message)

    def show_info(self, message: str):
        """Show info message"""
        self.status_label.configure(text=message)
        logger.info(message)

def main():
    """Main entry point"""
    try:
        # Set appearance mode
        ctk.set_appearance_mode("system")
        ctk.set_default_color_theme("blue")
        
        app = FioriAppSearchGUI()
        app.mainloop()
        
    except Exception as e:
        logger.error(f"Application failed to start: {e}")
        messagebox.showerror("Startup Error", f"Failed to start application: {e}")

if __name__ == "__main__":
    main()