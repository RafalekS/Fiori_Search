# Fiori App Search

A modern PyQt6 desktop application for searching and exploring SAP Fiori applications using the official Fiori Apps Library API.

![License](https://img.shields.io/badge/license-Internal-blue)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![PyQt6](https://img.shields.io/badge/PyQt6-6.6.0%2B-green)

## Features

- **Powerful Search**: Search by application name, transaction code, or Fiori ID
- **Comprehensive Details**: View app metadata, OData services, catalogs, business groups, and more
- **45 Themes**: Beautiful color themes with automatic persistence
- **Export Capabilities**: Export results to CSV or JSON format
- **Smart Caching**: Automatic result caching for improved performance
- **Threaded API Calls**: Non-blocking UI with progress indicators
- **Debug Mode**: View raw XML API responses for troubleshooting
- **Web Integration**: Open apps directly in Fiori Library website

## Quick Start

### Prerequisites

- Python 3.10 or higher
- pip (Python package installer)
- Internet connection (for API access)

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/RafalekS/Fiori_Search.git
   cd Fiori_Search
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### Running the Application

```bash
python main.py
```

For silent startup (no console window):
```bash
pythonw main.py
```

## Usage

1. **Search**: Enter an application name, transaction code, or Fiori ID and click Search
2. **Browse**: Click any result to view comprehensive details
3. **Sort**: Sort results by name, app ID, or application type
4. **Export**: Export results to CSV or JSON format
5. **Customize**: Choose from 45 themes via View → Themes menu

## Project Structure

```
Fiori_Search/
├── main.py                     # Application entry point
├── requirements.txt            # Python dependencies
├── modules/                    # Core application modules
│   ├── api_client.py          # API client for Fiori Library
│   ├── main_window.py         # Main window controller
│   ├── models.py              # Data models
│   └── theme_manager.py       # Theme management
├── config/                     # Configuration files
│   ├── config.json            # Application settings
│   ├── themes/themes.json     # Color themes
│   └── ui/main_window.ui      # Qt Designer UI file
├── logs/                       # Application logs
└── help/                       # Documentation
    ├── README.md              # Detailed documentation
    ├── TODO.md                # Development roadmap
    └── PROMPT.md              # Project requirements
```

## Configuration

Edit `config/config.json` to customize:
- API endpoint and timeout
- Cache size
- Window dimensions
- Default theme
- Log file location

## Documentation

For detailed documentation, see [help/README.md](help/README.md).

## Dependencies

- **PyQt6** (>=6.6.0) - GUI framework
- **requests** (>=2.31.0) - HTTP client for API calls

## Keyboard Shortcuts

| Key | Action |
|-----|--------|
| **Enter** | Execute search |
| **Ctrl+Q** | Quit application |
| **Ctrl+W** | Close window |

## Development

### Modifying the UI

Use Qt Designer to edit the UI:
```bash
pip install pyqt6-tools
designer config/ui/main_window.ui
```

### Adding Themes

Add theme data to `config/themes/themes.json` and restart the application.

## Troubleshooting

**No module named PyQt6**
```bash
pip install PyQt6
```

**API timeout errors**
- Check internet connection
- Increase `api_timeout` in `config/config.json`

**UI doesn't load**
- Ensure `config/ui/main_window.ui` exists
- Check `logs/fiori_search.log` for errors

## Version History

**v2.0** (2025-11-02)
- Complete rewrite in PyQt6 with modular architecture
- Added 45 color themes with persistence
- Improved UI layout and organization
- Enhanced error handling and logging
- Added comprehensive documentation

**v1.0** (2024)
- Original customtkinter implementation

## Credits

**Author:** Rafal Staska
**Organization:** Idorsia Pharmaceuticals
**License:** Internal use

Built with PyQt6 and the SAP Fiori Apps Library API.

## License

This software is for internal use only.
