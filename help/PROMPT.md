# Project Prompt - Fiori App Search PyQt6 Rewrite

## Initial Requirements

Rewrite the existing Fiori App Search application from customtkinter to PyQt6 with the following specifications:

### Functional Requirements
1. Search SAP Fiori Apps Library by application name, transaction code, or Fiori ID
2. Display search results in a sortable list
3. Show detailed application information in a panel
4. Export results to CSV or JSON
5. Debug mode to view raw API responses
6. Open selected applications in web browser
7. Cache search results for performance

### Technical Requirements
1. **Framework**: PyQt6 (not PySide6, not PyQt5)
2. **UI Design**: Use Qt Designer (.ui files) for GUI layout
3. **Architecture**: Modular design with separation of concerns:
   - Data models in separate module
   - API client in separate module
   - UI controller in separate module
   - Configuration externalized to JSON
4. **Threading**: Use QThread for API calls to keep UI responsive
5. **Configuration**: Externalized to config/config.json
6. **Project Structure**: Follow user preferences:
   - config/ folder for configuration files
   - help/ folder for documentation
   - backup/ folder for backups

### Preferences
- No hardcoded values - use configuration file
- Modular, maintainable code
- Comprehensive documentation
- Type hints where appropriate
- Proper error handling and logging
- Follow Qt best practices

### Deliverables
1. Modular Python source files
2. Qt Designer .ui file for main window
3. Configuration file (config.json)
4. Requirements.txt
5. Documentation (README.md, TODO.md, PROMPT.md)

## Implementation Plan

### Phase 1: Project Structure ✅
- Create config/, help/, backup/ folders
- Create requirements.txt

### Phase 2: Core Modules ✅
- models.py - FioriApp dataclass
- api_client.py - API communication with caching
- main.py - Application entry point

### Phase 3: UI Design ✅
- main_window.ui - Qt Designer layout
- main_window.py - Controller connecting UI to logic

### Phase 4: Features ✅
- Search with threading
- Sorting functionality
- Export to CSV/JSON
- Debug API viewer
- Web browser integration

### Phase 5: Documentation ✅
- help/README.md - User guide
- help/TODO.md - Progress tracking
- help/PROMPT.md - Requirements specification

## Success Criteria
- Application launches without errors
- Search returns results from Fiori Library API
- UI is responsive during searches
- Export functionality works
- All features from original app preserved
- Code is modular and maintainable
- Configuration is externalized
