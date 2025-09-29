# Krishi Sakhi

A lightweight Flask app that generates crop suggestions for a given Indian pincode, season and budget. The project runs locally and can optionally integrate with a model if you add the appropriate SDK.

Files you should have in the same folder:
- `app.py` (Flask frontend & routes)
- `crop_ai.py` (crop suggestion logic, geocoding, weather)

## Quick setup (Linux / macOS)
1. Open a terminal and cd to the folder containing `app.py` and `crop_ai.py`.
2. Create & activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

3. Upgrade pip and install dependencies:

```bash
python -m pip install --upgrade pip
pip install flask requests
```

4. Run the app:

```bash
python app.py
```

5. Open your browser at: `http://127.0.0.1:5000`

## Quick setup (Windows PowerShell)
1. Open PowerShell and cd to your project folder.
2. Create & activate venv:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1  # or activate.bat for cmd
```

3. Install dependencies:

```powershell
python -m pip install --upgrade pip
pip install flask requests
```

4. Run:

```powershell
python app.py
```

5. Open `http://127.0.0.1:5000` in your browser.

## Notes
- The app writes the generated recommendations to `crop_suggestions.txt` and reads from it to render the frontend. The UI is dark-themed and includes illustrative images loaded from Unsplash.
- The `crop_ai.py` file may include an embedded API key if you copied it earlier; for production, move keys into environment variables and reference them with `os.environ.get("GOOGLE_API_KEY")`.
- If you want model-backed richer outputs, install the SDK used by `crop_ai.py` (the file currently attempts to import `temp` as `genai`). If not present, the app uses a deterministic rule-based fallback.

## Stopping
- Press `Ctrl+C` in the terminal to stop the Flask server.
- Deactivate venv with `deactivate`.

## Troubleshooting
- If geocoding returns `N/A`, the Nominatim service may be rate-limiting or blocked — try again later or use a different pincode.
- If weather fetch fails, the app falls back to default seasonal values.

If you want, I can also add local image assets instead of hotlinking Unsplash, or create a small setup script to automate the steps above.
