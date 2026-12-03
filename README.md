NutriLens --- Food Nutrition Analyzer


NutriLens is a Streamlit application that helps users understand the
food in a meal photo. It uses the Gemini API to recognize visible foods,
estimate edible portions, and generate approximate nutrition
information.
Nutrition results are estimates for general food awareness. They are
not medical advice or a substitute for laboratory analysis or guidance
from a qualified nutrition professional.

Features
- Upload a meal photo (JPG, JPEG, or PNG).
- AI food recognition for visible food items.
- Food category and likely cooking-method estimation.
- Estimated edible weight in grams, editable by the user.
- Name correction fields only for foods marked as uncertain by the AI.
- Nutrition estimates for:
  - Calories
  - Carbohydrates
  - Protein
  - Fiber
  - Total sugar
  - Added sugar
- Nutrition dashboard for the latest analysed meal.
- Daily calorie/protein tracking and food journal.
- Local journal storage in data/food_journal.json.
- Automatic retry handling for temporary Gemini 503 overload errors,
  with an optional backup model.
Tech stack
- Python
- Streamlit
- Google Gemini API (google-genai)
- Pillow (image handling)
- Pandas
- python-dotenv
Project structure
FoodNutritionNew/
├── NutriLens_Gemini35_Fixed.py   # Main Streamlit application
├── .env                          # API key and model configuration (keep private)
├── requirements.txt               # Python dependencies
└── data/
    └── food_journal.json         # Locally saved meal journal (created by the app)
The main Python filename can be different in your project. Use the
filename you actually have in the streamlit run command.
Setup
1. Install Python
Use Python 3.10 or newer. Create and activate a virtual environment if
you prefer to keep project packages separate.

macOS / Linux:
python3 -m venv .venv
source .venv/bin/activate
2. Install dependencies
Install the project dependencies:
pip install streamlit pandas pillow python-dotenv google-genai
If your project has a requirements.txt file, you can instead run:
pip install -r requirements.txt
3. Create your Gemini API key
Create an API key in Google AI Studio, then add it to a .env file in
the same folder as the main Python app.

Example .env:
GEMINI_API_KEY=put_your_private_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_FALLBACK_MODEL=gemini-3.8-flash
Use model IDs that are currently available to your Google AI Studio /
Gemini API project. Model availability and access can vary. If a model
ID is unavailable to your account, replace it with an available model
ID.

Never commit your .env file or share your API key.
4. Run the app
From the project folder, run:
streamlit run NutriLens_Gemini35_Fixed.py
Replace NutriLens_Gemini35_Fixed.py with your actual main Python
filename if it is different.

Streamlit will print a local URL, usually:
http://localhost:8501
Open that URL in your browser.
How to use
1. Open Analyze a meal.
2. Upload a clear photo of your food.
3. Select Identify my food.
4. Review the recognized foods and estimated portions.
5. If the model marks a food as uncertain, confirm or correct its name.
6. Adjust the edible portion weight in grams if needed.
7. Select Calculate nutrition.
8. View the current meal in Nutrition dashboard.
9. Check saved meal history and daily progress in Daily calorie
   tracker and Food journal.
A top-down or slightly angled image with visible portions generally
helps recognition. Try to avoid very dark, blurry, or heavily obstructed
photos.
Gemini overload / 503 errors
A Gemini 503 UNAVAILABLE error usually means the requested model is
temporarily busy or unavailable. The app retries temporary overload
errors and can try the configured backup model.

If you still see an overload message:
- Wait a few minutes and try again.
- Check that the primary and backup model IDs are available to your
  API key.
- Check your internet connection and Gemini API status.
- Do not expose your API key in screenshots, logs, or public
  repositories.
Retries cannot guarantee that a model will be available during a
provider outage.
Data and privacy
- The .env file contains your private API key and should remain
  local.
- Meal journal data is stored locally in data/food_journal.json by
  this app.
- Food photos are sent to the Gemini API when you request recognition
  or nutrition analysis.
- Do not upload photos or personal information you do not have
  permission to share.
- Back up your data/ folder if you want to preserve your local
  journal.
Limitations
- Food identity, portion weight, cooking method, and nutrition are AI
  estimates.
- Hidden ingredients, oil, sauces, recipe differences, and camera
  angle can affect estimates.
- The app cannot reliably infer exact nutrition from an image alone.
- Gemini API access, quotas, model availability, and response speed
  depend on Google's service and your API project.
- The app is intended for learning and general nutrition awareness,
  not clinical or dietetic use.
Deployment
For Streamlit Community Cloud or another hosting service:
1. Push the app code and requirements.txt to your repository.
2. Do not upload .env or your API key.
3. Add GEMINI_API_KEY, GEMINI_MODEL, and optional
   GEMINI_FALLBACK_MODEL through the hosting platform's
   secrets/settings.
4. Set the main Python file as the app entry point.
5. Confirm the host has permission to access the Gemini API.
