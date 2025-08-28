#!/bin/bash

echo "🏥 Pharmacy Patient Profile Assistant - Quick Setup"
echo "================================================"
echo

echo "📦 Creating virtual environment..."
python3 -m venv .venv
if [ $? -ne 0 ]; then
    echo "❌ Error: Python not found or virtual environment creation failed"
    echo "Please install Python 3.8+ from https://python.org"
    exit 1
fi

echo "✅ Virtual environment created successfully!"

echo
echo "🔧 Activating virtual environment..."
source .venv/bin/activate

echo
echo "📥 Installing dependencies..."
pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "❌ Error: Failed to install dependencies"
    exit 1
fi

echo
echo "🚀 Starting the application..."
echo
echo "🌐 The app will open in your browser at: http://localhost:8501"
echo
echo "💡 To stop the app, press Ctrl+C in this terminal"
echo

streamlit run app.py
