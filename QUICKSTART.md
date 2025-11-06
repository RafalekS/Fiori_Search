# Quick Start Guide

## Installation

1. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

## Running the Application

```powershell
python main.py
```

## What's New in v2.0

### Fixed Issues
- ✅ PyQt6 compatibility (removed deprecated high DPI attributes)
- ✅ Organized folder structure

### New Structure
```
fiori/
├── main.py              # Entry point
├── modules/             # All Python modules
├── config/
│   ├── config.json     # Settings
│   └── ui/             # UI files
├── logs/                # Log files
└── help/                # Documentation
```

### Key Changes from CustomTkinter Version
- PyQt6 instead of customtkinter
- Modular architecture (separate modules)
- UI designed in Qt Designer (.ui files)
- Externalized configuration
- Professional logging
- Thread-safe API calls

## First Run

The application will:
1. Load configuration from `config/config.json`
2. Load UI from `config/ui/main_window.ui`
3. Create log file in `logs/fiori_search.log`
4. Display the main window

## Common Issues

### PyQt6 not installed
```powershell
pip install PyQt6
```

### Missing directories
The app expects these directories to exist:
- `config/ui/`
- `modules/`
- `logs/`

### Import errors
Make sure you run from the project root directory where `main.py` is located.

## Next Steps

See `help/README.md` for full documentation.
