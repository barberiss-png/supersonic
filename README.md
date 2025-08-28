# 🏥 Pharmacy Patient Profile Assistant

A modern, HIPAA-compliant web application for managing pharmacy patient profiles and prescription information.

## ✨ Features

- **Patient Verification**: Secure patient identification using name and DOB
- **Prescription Management**: View medication status, quantities, and refills
- **Dark Theme UI**: Beautiful dark interface with red, light pink, and black accents
- **Real-time Data**: Instant patient profile display with prescription details
- **HIPAA Compliant**: All PHI stays local on your device

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- pip

### Installation
```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/pharmacy-patient-assistant.git
cd pharmacy-patient-assistant

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Running the Application
```bash
streamlit run app.py
```

Open your browser and go to: http://localhost:8501

## 📱 How to Use

1. **Load Sample Data**: Click "Load Data" in the sidebar with "Use sample dataset" checked
2. **Go to Assistant Tab**: Click on the "Assistant" tab
3. **Verify Patient**: Enter patient information (e.g., John Smith, DOB: 03151985)
4. **View Profile**: See the complete patient profile with prescription details

## 🎨 UI Components

- **Patient Profile Cards**: Name, DOB, Total Prescriptions, Patient ID
- **Status Overview**: Ready for Pickup, Expired, Refills Available
- **Prescription Details**: Organized by status with visual indicators
- **Dark Theme**: Professional appearance with red, light pink, and black accents

## 🏗️ Project Structure

```
pharmacy-patient-assistant/
├── app.py                 # Main Streamlit application
├── src/
│   ├── data.py           # Data loading and processing
│   ├── assistant.py      # Patient verification and profile display
│   ├── hipaa.py          # HIPAA compliance functions
│   ├── dashboard.py      # Dashboard tab functionality
│   └── training.py       # Training tab functionality
├── .streamlit/
│   └── config.toml      # Streamlit configuration and theme
├── requirements.txt      # Python dependencies
└── README.md            # This file
```

## 🔧 Configuration

The application uses a custom dark theme defined in `.streamlit/config.toml`:

```toml
[theme]
primaryColor = "#FF6B6B"
backgroundColor = "#000000"
secondaryBackgroundColor = "#1A1A1A"
textColor = "#FFB6C1"
```

## 📊 Sample Data

The application includes mock pharmacy data for testing:
- 200+ patient records
- Multiple prescription types
- Various pickup statuses
- Refill information

## 🛡️ Security Features

- **Local Data Processing**: All PHI remains on your device
- **No External APIs**: Patient verification happens locally
- **Data Masking**: Sensitive information is masked in displays
- **Session Management**: Secure session state handling

## 🐛 Troubleshooting

### Common Issues

1. **Port Already in Use**: Kill existing Python processes or use a different port
2. **Import Errors**: Ensure all dependencies are installed with `pip install -r requirements.txt`
3. **Data Not Loading**: Check that sample data checkbox is selected in sidebar

### Getting Help

If you encounter issues:
1. Check the terminal for error messages
2. Verify all dependencies are installed
3. Ensure you're using Python 3.8+

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- Built with Streamlit
- Designed for pharmacy workflow optimization
- HIPAA compliance focused
- Modern UI/UX principles

---

**Made with ❤️ for better pharmacy patient care**






