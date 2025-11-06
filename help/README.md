# Fiori App Search

A modern PyQt6 desktop application for searching and exploring SAP Fiori applications using the official Fiori Apps Library API.

## Overview

This application provides a powerful interface to search the SAP Fiori Apps Library database and view comprehensive details about Fiori applications including:
- **Application metadata**: Name, ID, type, frontend/backend versions
- **OData services**: Service definitions and endpoints
- **Technical catalogs**: Technical catalog assignments
- **Business catalogs**: Business catalog assignments
- **Business groups**: Group assignments and descriptions
- **Pages and spaces**: Page and space information
- **Form factors**: Device compatibility (desktop, tablet, phone)
- **Intents**: Navigation intents and parameters

## Key Features

### Search & Discovery
- **Powerful Search**: Search by application name, transaction code, or Fiori ID
- **Smart Caching**: Automatic result caching for improved performance (configurable cache size)
- **Result Sorting**: Sort results by name, app ID, or application type

### Data Display
- **Detailed Information**: View comprehensive app details in organized, scrollable sections
- **Structured Layout**: 2-column grid for basic info, dedicated sections for catalogs, groups, pages, and spaces
- **Read-only Fields**: All data fields are read-only to prevent accidental modifications

### Export & Integration
- **Export Capabilities**: Export search results to CSV or JSON format for further analysis
- **Web Integration**: Open apps directly in the official Fiori Library website with one click
- **Debug Mode**: View raw XML API responses for troubleshooting

### Customization
- **45 Themes**: Beautiful color themes accessible via View → Themes menu
- **Theme Persistence**: Your theme selection is automatically saved and restored on next launch
- **Configurable**: All settings in `config/config.json` (API endpoint, timeout, cache size, window size, theme)

### Performance
- **Threaded API Calls**: Non-blocking background API requests keep UI responsive
- **Loading Indicators**: Progress dialogs during search operations
- **Efficient Parsing**: Fast XML parsing of API responses

## Quick Start

### Prerequisites
- Python 3.10 or higher
- pip (Python package installer)
- Internet connection (for API access)

### Installation

1. Clone or download the repository
2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

### Running the Application

```powershell
python main.py
```

**For silent startup (no console window):**
```powershell
pythonw main.pyw
```
Or rename `main.py` to `main.pyw` and double-click it.

## Configuration

All application settings are stored in `config/config.json`:

```json
{
  "api_base_url": "https://fioriappslibrary.hana.ondemand.com",
  "api_timeout": 30,
  "cache_size": 50,
  "max_search_length": 100,
  "window_title": "Fiori App Search",
  "window_width": 1400,
  "window_height": 800,
  "theme": "Espresso",
  "stylesheet_file": "",
  "ui_file": "config/ui/main_window.ui",
  "log_file": "logs/fiori_search.log"
}
```

### Configuration Options

- **api_base_url**: SAP Fiori Apps Library API endpoint (normally no need to change)
- **api_timeout**: Request timeout in seconds (default: 30)
- **cache_size**: Maximum number of cached search results (default: 50)
- **max_search_length**: Maximum characters allowed in search field (default: 100)
- **window_width / window_height**: Initial window dimensions in pixels
- **theme**: Default theme name (auto-updated when you select a theme in the UI)
  - 45 themes available in `config/themes/themes.json`
  - Popular themes: Atom, Dracula, Espresso, Monokai, Solarized Dark/Light
- **stylesheet_file**: Path to custom Qt stylesheet (optional, leave empty for theme-based styling)

## Project Structure

```
fiori/
├── main.py                 # Application entry point
├── requirements.txt        # Python dependencies
├── modules/
│   ├── __init__.py        # Package initialization
│   ├── models.py          # Data models
│   ├── api_client.py      # API client for Fiori Library
│   └── main_window.py     # Main window controller
├── config/
│   ├── config.json        # Application configuration
│   ├── themes/
│   │   └── themes.json    # 45 color themes
│   └── ui/
│       └── main_window.ui # Qt Designer UI file
├── logs/
│   └── fiori_search.log   # Application log file
├── help/
│   ├── README.md          # This file
│   ├── TODO.md            # Progress tracking
│   └── PROMPT.md          # Project requirements
├── backup/                # Backup storage
└── themes/                # Custom themes (legacy from CTk version)
```

## How to Use

### Basic Workflow

1. **Search for Apps**
   - Enter a search term in the search field:
     - Application name (e.g., "Purchase Order")
     - Transaction code (e.g., "MM01")
     - Fiori ID (e.g., "F0001")
   - Click **🔍 Search** or press **Enter**
   - Wait for results to load (loading dialog will appear)

2. **Browse Results**
   - Results appear in the left panel list
   - Sort by **name**, **app_id**, or **type** using the dropdown
   - Click any app in the list to view details

3. **View Details**
   - Right panel shows comprehensive app information:
     - Basic info (name, ID, type, versions, OData services)
     - Technical Catalog(s)
     - Business Catalog(s)
     - Business Group(s)
     - Page(s) and Space(s)
     - Additional info (intents, roles, form factors)

4. **Export Results**
   - Click **📁 Export** to save results
   - Choose format: CSV or JSON
   - Select save location

5. **Additional Features**
   - **🗑️ Clear**: Clear current results
   - **🔍 Debug API**: View raw XML response (for troubleshooting)
   - **🌐 Open in Fiori Library**: View selected app in web browser

6. **Customize Appearance**
   - Go to **View → Themes**
   - Select from 45 color themes
   - Your choice is saved automatically

## Keyboard Shortcuts

| Key | Action |
|-----|--------|
| **Enter** | Execute search (when search field is focused) |
| **Ctrl+Q** | Quit application |
| **Ctrl+W** | Close window |

## Technical Architecture

### Design Pattern: MVC (Model-View-Controller)

The application follows a modular MVC-like architecture for maintainability and separation of concerns:

**Model Layer:**
- `modules/models.py` - FioriApp dataclass for application data
- `modules/api_client.py` - FioriAPIClient handles all API communication and XML parsing

**View Layer:**
- `config/ui/main_window.ui` - UI design in Qt Designer format (XML)
- `modules/theme_manager.py` - Dynamic stylesheet generation from color themes

**Controller Layer:**
- `modules/main_window.py` - MainWindow controller connects UI to business logic
- `main.py` - Application bootstrap, configuration loading, and initialization

### Key Design Decisions

**Threading:**
- QThread workers for API calls (SearchWorker, DebugWorker)
- Keeps UI responsive during network operations
- Signal/slot pattern for thread-safe communication

**Caching:**
- LRU-style cache with configurable size (default: 50 searches)
- Reduces API calls for repeated searches
- Cache is in-memory only (not persisted)

**Data Parsing:**
- SAP uses combined field format: `$ID$$Description$ * $ID2$$Description2$`
- Custom parser extracts structured data for display
- Handles missing/empty fields gracefully

**Configuration:**
- JSON-based configuration for easy editing
- Theme preference auto-saved on change
- Validates config on startup

## Development Guide

### Modifying the UI

1. **Using Qt Designer (Recommended):**
   ```powershell
   # Install Qt Designer (if not already installed)
   pip install pyqt6-tools

   # Open UI file
   designer config/ui/main_window.ui
   ```
2. Make your changes in the visual editor
3. Save the file
4. No compilation needed - `loadUi()` loads the XML directly
5. Run the app to see changes

### Adding New Features

**To add a new search filter:**
1. Add UI controls to `main_window.ui`
2. Add connection in `main_window.py` → `_setup_connections()`
3. Implement handler method

**To add a new export format:**
1. Add file type to `export_results()` method
2. Implement export method (e.g., `_export_to_xml()`)

**To add a new theme:**
1. Add theme data to `config/themes/themes.json`
2. Restart app - theme will appear in View → Themes menu

### Logging

Application logs are written to:
- **Console** (stdout) - real-time logging during development
- **File** (`logs/fiori_search.log`) - persistent logs for troubleshooting

**Log levels:**
- INFO: Normal operations (default)
- WARNING: Potential issues
- ERROR: Errors with stack traces

**To change log level**, edit `main.py`:
```python
logging.basicConfig(level=logging.DEBUG)  # More verbose
```

### Dependencies

Core dependencies (see `requirements.txt`):
- **PyQt6** (>=6.6.0) - GUI framework
- **requests** (>=2.31.0) - HTTP client for API calls

### Code Style

- Follow PEP 8 guidelines
- Use type hints where appropriate
- Document functions with docstrings
- Keep functions focused and modular

## Troubleshooting

### Common Issues

**"No module named PyQt6"**
```powershell
pip install PyQt6
```

**"Failed to load themes"**
- Ensure `config/themes/themes.json` exists
- Check file is valid JSON

**"API timeout errors"**
- Check internet connection
- Increase `api_timeout` in `config/config.json`

**"UI doesn't load"**
- Ensure `config/ui/main_window.ui` exists
- Check file is valid XML

**Search returns no results**
- Try different search terms
- Use Debug API to view raw response
- Check API endpoint is accessible

### Getting Help

1. Check `logs/fiori_search.log` for error messages
2. Enable DEBUG logging for more details
3. Use Debug API feature to inspect API responses
4. Check configuration in `config/config.json`

## Credits

**Author:** Rafal Staska (rafal.staska@ext.idorsia.com)
**Organization:** Idorsia Pharmaceuticals
**License:** Internal use

**Built with:**
- PyQt6 - GUI framework
- SAP Fiori Apps Library API - Data source
- Python 3.10+ - Programming language

## Version History

**v2.0** (2025-11-02)
- Complete rewrite in PyQt6 with modular architecture
- Added 45 color themes with persistence
- Improved UI layout and organization
- Added theme manager with dynamic stylesheet generation
- Reorganized project structure (modules, config, logs folders)
- Enhanced error handling and logging
- Added comprehensive documentation

**v1.0** (2024)
- Original customtkinter implementation
- Basic search and display functionality
