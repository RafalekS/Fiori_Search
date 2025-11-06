"""
Main entry point for Fiori App Search application.
"""
import sys
import json
import logging
from pathlib import Path

from PyQt6.QtWidgets import QApplication, QMessageBox

from modules.main_window import MainWindow


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/fiori_search.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def load_config() -> dict:
    """
    Load configuration from config.json file.

    Returns:
        Configuration dictionary

    Raises:
        FileNotFoundError: If config file doesn't exist
        json.JSONDecodeError: If config file is invalid
    """
    config_path = Path('config/config.json')

    if not config_path.exists():
        logger.error(f"Configuration file not found: {config_path}")
        raise FileNotFoundError(f"Configuration file not found: {config_path}")

    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)

    logger.info("Configuration loaded successfully")
    return config


def load_stylesheet(stylesheet_path: str) -> str:
    """
    Load Qt stylesheet from file.

    Args:
        stylesheet_path: Path to stylesheet file

    Returns:
        Stylesheet content as string
    """
    try:
        with open(stylesheet_path, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        logger.warning(f"Failed to load stylesheet: {e}")
        return ""


def main():
    """Main application entry point"""
    try:
        # Create Qt application
        app = QApplication(sys.argv)
        app.setApplicationName("Fiori App Search")
        app.setOrganizationName("Idorsia")

        # Note: In PyQt6, high DPI scaling is enabled by default
        # No need to set AA_EnableHighDpiScaling or AA_UseHighDpiPixmaps

        # Load configuration
        config = load_config()

        # Load stylesheet if configured
        if 'stylesheet_file' in config:
            stylesheet = load_stylesheet(config['stylesheet_file'])
            if stylesheet:
                config['stylesheet'] = stylesheet

        # Create and show main window
        window = MainWindow(config, app)
        window.show()

        logger.info("Application started successfully")

        # Run application event loop
        sys.exit(app.exec())

    except FileNotFoundError as e:
        logger.error(f"Startup error: {e}")
        QMessageBox.critical(None, "Configuration Error", str(e))
        sys.exit(1)
    except json.JSONDecodeError as e:
        logger.error(f"Invalid configuration file: {e}")
        QMessageBox.critical(None, "Configuration Error", f"Invalid configuration file: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Application failed to start: {e}", exc_info=True)
        QMessageBox.critical(None, "Startup Error", f"Failed to start application: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
