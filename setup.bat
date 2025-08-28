@echo off
echo 🏥 Pharmacy Patient Profile Assistant - Quick Setup
echo ================================================
echo.

echo 📦 Creating virtual environment...
python -m venv .venv
if %errorlevel% neq 0 (
    echo ❌ Error: Python not found or virtual environment creation failed
    echo Please install Python 3.8+ from https://python.org
    pause
    exit /b 1
)

echo ✅ Virtual environment created successfully!

echo.
echo 🔧 Activating virtual environment...
call .venv\Scripts\activate.bat

echo.
echo 📥 Installing dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo ❌ Error: Failed to install dependencies
    pause
    exit /b 1
)

echo.
echo 🚀 Starting the application...
echo.
echo 🌐 The app will open in your browser at: http://localhost:8501
echo.
echo 💡 To stop the app, press Ctrl+C in this window
echo.

streamlit run app.py

pause
