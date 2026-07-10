# Salary & Expense Manager

A friendly Flask app for tracking salary, income, expenses, and loan records in one place.

## Features
- Secure login and account creation
- Manage salary and currency
- Add income and expense entries
- Organize categories
- Track people or staff with loans

## Run locally
1. Create a virtual environment
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
2. Install dependencies
   ```powershell
   pip install -r requirements.txt
   ```
3. Start the app
   ```powershell
   python app.py
   ```
4. Open http://127.0.0.1:5000

## Deploy for free
This app is ready to deploy on common free platforms such as:
- Render
- Railway
- Fly.io
- PythonAnywhere

### Suggested deployment notes
- Use the included Procfile
- Set the PORT environment variable
- Keep the Python runtime version aligned with runtime.txt

## Render: Get Service ID & API Key

1. Create and push your GitHub repo (see above). Do NOT commit secrets.
2. Find your Render service ID:
   - Open your service in the Render dashboard and copy the `id` from the service settings, or
   - Use the Render API (replace `<API_KEY>`):
```bash
curl -H "Authorization: Bearer <API_KEY>" https://api.render.com/v1/services
```
  and look for the `id` field for your service.
3. Create an API key on Render: Dashboard → Account → API Keys → "Generate API Key". Copy the key immediately.
4. In your GitHub repository: Settings → Secrets and variables → Actions → New repository secret.
   - Add `RENDER_SERVICE_ID` with the service id value.
   - Add `RENDER_API_KEY` with the API key value.
5. Push to `main` — the GitHub Actions workflow will trigger and call the Render API to deploy.

Security note: Treat `RENDER_API_KEY` like a password. Do not share or commit it.
