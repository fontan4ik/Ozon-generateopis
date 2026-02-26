@echo off
echo ===================================
echo Starting Ozon SEO Pipeline Web UI
echo ===================================
echo.

cd /d "%~dp0.."

echo Starting Streamlit web server...
echo The web interface will open in your browser at: http://localhost:8501
echo.
echo Press Ctrl+C to stop the server
echo.

echo. | python -m streamlit run src/web_ui.py

pause
