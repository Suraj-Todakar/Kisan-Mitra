# 🌾 Kisan Mitra

AI-powered smart farming platform that helps farmers make better decisions with crop recommendations, fertilizer suggestions, plant disease detection, yield prediction, and weather and market price insights.

## ✨ Features

- 🌱 **Crop Recommendation:** suggests the best crop based on soil nutrients (N, P, K), pH, rainfall, temperature and humidity
- 🧪 **Fertilizer Suggestion:** recommends fertilizer for the chosen crop and soil condition
- 🍃 **Plant Disease Detection:** upload a leaf photo and get the disease name and treatment advice
- 📈 **Yield Prediction:** estimates expected crop yield
- ⛅ **Weather Insights:** live weather and forecast for the farmer's location
- 💰 **Market Prices:** current mandi prices for crops
- 🌐 **Multilingual Support:** <confirm languages, e.g. English, Kannada, Hindi>

## 🛠️ Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | <e.g. React / HTML, CSS, JS> |
| Backend | <e.g. Flask / Node.js / Django> |
| ML / AI | <e.g. scikit-learn, TensorFlow / Keras, CNN> |
| Database | <e.g. MongoDB / SQLite / none> |
| APIs | <e.g. OpenWeatherMap, Agmarknet> |

## 📁 Project Structure

```
Kisan-Mitra/
├── <backend or app folder>
├── <frontend folder>
├── <models folder>
├── requirements.txt
└── README.md
```

## 🚀 Getting Started

### Prerequisites
- Python 3.x <and Node.js if used>
- Git

### Installation

```bash
# Clone the repository
git clone https://github.com/Suraj-Todakar/Kisan-Mitra.git
cd Kisan-Mitra

# Create a virtual environment (optional but recommended)
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

# Install dependencies
pip install -r requirements.txt
```

### Environment Variables

Create a `.env` file in the project root:

```
WEATHER_API_KEY=your_key_here
# add other keys your project uses
```

### Run the App

```bash
<your run command, e.g. python app.py>
```

Then open `http://localhost:5000` in your browser.

## 📸 Screenshots

<Add screenshots here: ![Home](screenshots/home.png)>

## 🔮 Future Improvements

- Voice assistant for low-literacy users
- Mobile app version
- Offline mode for low-connectivity areas
- More crops and regional languages

## 🤝 Contributing

Contributions are welcome. Fork the repo, create a branch, and open a pull request.

## 👤 Author

**Suraj Todakar**
GitHub: [@Suraj-Todakar](https://github.com/Suraj-Todakar)
