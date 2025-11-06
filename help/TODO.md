# TODO - Fiori App Search

## Current Status
Application rewritten in PyQt6 with modular architecture and organized folder structure - ready for testing.

## Completed (2025-11-02)
- ✅ Created modular project structure (models, api_client, main_window, main)
- ✅ Designed main_window.ui in Qt XML format
- ✅ Implemented FioriApp data model
- ✅ Implemented FioriAPIClient with caching
- ✅ Implemented MainWindow controller with threading
- ✅ Created configuration system (config.json)
- ✅ Added export functionality (CSV/JSON)
- ✅ Added debug mode for API troubleshooting
- ✅ Implemented sorting functionality
- ✅ Created documentation (README.md)
- ✅ Created requirements.txt
- ✅ Fixed PyQt6 high DPI attribute compatibility issue
- ✅ Reorganized files into proper folder structure:
  - UI files → config/ui/
  - Python modules → modules/
  - Logs → logs/
- ✅ Updated all import paths
- ✅ Created modules package with __init__.py
- ✅ Integrated theme system with 45 color themes
- ✅ Added View → Themes menu to UI
- ✅ Created ThemeManager module for Qt stylesheet generation
- ✅ Connected theme selection to config.json
- ✅ Theme preference persists across sessions (auto-saved to config.json)

## Testing Required
- Test application launch and UI loading
- Test search functionality with various queries
- Test sorting by name, ID, type
- Test export to CSV and JSON
- Test debug API viewer
- Test web browser integration
- Verify threading and loading dialog work correctly
- Test theme switching (View → Themes menu)
- Verify themes apply correctly to all UI elements

## Future Enhancements
- Add keyboard shortcut for clear (Escape key)
- Add F5 shortcut for search refresh
- Add Ctrl+L shortcut for search field focus
- Add recent searches history
- Add favorites/bookmarking feature
- Add custom Qt stylesheet support
- Add dark/light theme toggle
- Add filter options (by type, version, etc.)
- Add advanced search with multiple criteria
- Add application comparison feature
- Add configuration GUI settings dialog
- Add auto-update check
- Create Windows installer (.exe with PyInstaller)
- Add unit tests
- Add integration tests for API client

## Known Issues
None yet - pending initial testing.

## Notes
- Original customtkinter version backed up as f_search.pyw
- UI can be edited visually using Qt Designer (main_window.ui)
- Configuration is externalized to config/config.json
- All strings are hardcoded - could be externalized for i18n
