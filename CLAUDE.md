# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

SAP Fiori App Search - A Python desktop application that searches the SAP Fiori Apps Library using the OData API and displays detailed application metadata in a customtkinter-based GUI.

## Architecture

### Single-File Application
The entire application is contained in `f_search.pyw` - a monolithic Python file with the following key components:

1. **FioriAPIClient** (lines 54-166): Handles all API communication
   - Searches Fiori Apps Library via OData XML endpoint
   - Implements result caching (max 50 searches)
   - Parses XML responses using ElementTree
   - Base URL: `https://fioriappslibrary.hana.ondemand.com`

2. **FioriApp dataclass** (lines 29-52): Data model for application metadata
   - Contains 17 fields including app_name, app_id, versions, catalogs, OData services, etc.
   - Uses `@property display_name` for listbox display

3. **FioriAppSearchGUI** (lines 193-1007): Main CTk window
   - Search interface with validation and async threading
   - Split-pane layout: app list (left) + details panel (right)
   - Details panel uses 2-column compact layout for basic fields
   - Structured sections for catalogs, business groups, pages, spaces

4. **LoadingDialog** (lines 168-191): Modal progress indicator for searches

### Data Flow
1. User enters search term → validation (lines 495-510)
2. Background thread performs API call (lines 532-545)
3. XML parsing extracts app data with SAP's combined field format (lines 108-151)
4. Results populate listbox, sorted by name/ID/type
5. App selection triggers detail panel update with parsed structured data

### SAP Combined Field Format
API returns data in format: `$ID$$Description$ * $ID2$$Description2$`
- Parser in `_parse_combined_field()` (lines 678-700)
- Handles technical catalogs, business catalogs, groups, pages, spaces
- Splits on `' * '` delimiter and extracts ID/description pairs

## Key Features

- **Theming**: Uses custom JSON themes in `/themes/` directory (customtkinter format)
  - Default theme: `themes\rafs3.json` (hardcoded at line 61)
  - Theme structure: CTk component configs with colors, borders, fonts

- **Export**: CSV and JSON export of search results (lines 819-903)

- **Debug Mode**: Shows raw API field data for troubleshooting (lines 905-981)

- **Keyboard Shortcuts**:
  - Enter: Search
  - F5: Search
  - Ctrl+L: Focus search field
  - Escape: Clear results

## Running the Application

```powershell
python f_search.pyw
```

The `.pyw` extension runs without console window on Windows.

## Dependencies

Required packages (not in requirements.txt - check imports):
- customtkinter
- CTkListbox (third-party CTk widget)
- requests
- Standard library: xml.etree.ElementTree, threading, webbrowser, json, csv, logging, tkinter

## Important Implementation Details

- **Thread Safety**: API calls run in background threads, UI updates via `self.after(0, callback)`
- **Listbox Issues**: Sort operations include error handling for race conditions (lines 588-638)
- **API Timeout**: 30 seconds (Config.API_TIMEOUT)
- **Input Validation**: Max 100 chars, sanitizes `<>"'&` characters
- **Cache Management**: FIFO eviction when cache exceeds 50 entries

## Configuration

Configuration is defined in the `Config` class (lines 21-27):
- No external config file
- All settings are class constants
- To modify theme: change line 61 theme path
- To modify API endpoint: change Config.API_BASE_URL

## Debugging

- Use "Debug API" button to view raw XML field data
- Logging configured at INFO level (line 17)
- Opens Fiori Library website for selected app or search term
