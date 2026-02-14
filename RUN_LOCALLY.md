# Run the Project on Your Laptop

Follow these steps in order.

---

## Prerequisites

1. **Python 3.10 or 3.11** – [Download](https://www.python.org/downloads/)
2. **Node.js 18+** – [Download](https://nodejs.org/)
3. **PostgreSQL** – [Download](https://www.postgresql.org/download/windows/)

---

## Step 1: PostgreSQL Setup

1. Install PostgreSQL (remember the password you set for user `postgres`).
2. Open **pgAdmin** or **psql** and create a database:
   ```sql
   CREATE DATABASE voting_system;
   ```
3. Note your details:
   - **Username:** usually `postgres`
   - **Password:** the one you set
   - **Host:** `localhost`
   - **Port:** `5432`
   - **Database:** `voting_system`

---

## Step 2: Open Terminal in Project Folder

Open PowerShell or Command Prompt and go to the project folder:

```powershell
cd "c:\Users\Lap Tech\Downloads\FABVS2\FABVS2"
```

---

## Step 3: Python Virtual Environment & Backend

Run these commands (replace `YOUR_POSTGRES_PASSWORD` with your real PostgreSQL password):

```powershell
# Create virtual environment
python -m venv .venv

# Activate it (PowerShell)
.\.venv\Scripts\Activate.ps1

# If you get an execution policy error, run first:
# Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Set database URL (use YOUR password)
$env:DATABASE_URL = "postgresql://postgres:YOUR_POSTGRES_PASSWORD@localhost:5432/voting_system"

# Optional: for DeepFace/TensorFlow
$env:TF_USE_LEGACY_KERAS = "1"
$env:TF_KERAS = "1"

# Install Python dependencies (may take a few minutes)
pip install --upgrade pip
pip install -r requirements.txt

# Start the backend server
uvicorn backend.main:app --host 127.0.0.1 --port 5000 --reload
```

Leave this window open. Backend will be at **http://127.0.0.1:5000** and API docs at **http://127.0.0.1:5000/docs**.

---

## Step 4: Frontend (New Terminal)

Open a **second** PowerShell window:

```powershell
cd "c:\Users\Lap Tech\Downloads\FABVS2\FABVS2\Frontend"

# Install dependencies (first time only)
npm install

# Start the frontend
npm run dev
```

Leave this window open. Frontend will be at **http://localhost:3000**.

---

## Step 5: Use the App

1. In your browser go to **http://localhost:3000**.
2. **Register** – use email, password, name, face capture.
3. **Admin** – go to Admin → Login with `admin` / `admin123`, then approve voters so they can vote.
4. **Vote** – use your Voter ID and face verification, then cast a vote.

---

## Quick Start (One Script)

You can use the provided script. **Edit the password** in `start-all.ps1` first:

- Open `start-all.ps1` and change:
  `$env:DATABASE_URL = "postgresql://postgres:1234@localhost:5432/voting_system"`
  to your real password instead of `1234`.

Then run:

```powershell
cd "c:\Users\Lap Tech\Downloads\FABVS2\FABVS2"
.\start-all.ps1
```

This starts both backend and frontend in separate windows.

---

## Troubleshooting

| Problem | Solution |
|--------|----------|
| **ExecutionPolicy** error when activating venv | Run: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` |
| **Database connection failed** | Check PostgreSQL is running, password in `DATABASE_URL` is correct, and database `voting_system` exists. |
| **Frontend can't reach backend** | Ensure backend is running on port 5000. Frontend uses `http://127.0.0.1:5000` (see `Frontend/.env` or `vite.config.js`). |
| **Port 5000 in use** | Use another port: `uvicorn backend.main:app --host 127.0.0.1 --port 5001 --reload` and set `VITE_API_URL=http://127.0.0.1:5001` in Frontend. |
| **DeepFace / TensorFlow slow or errors** | First run may download models. Ensure `TF_USE_LEGACY_KERAS=1` and `TF_KERAS=1` are set. |

---

## Summary

- **Backend:** `http://127.0.0.1:5000`
- **API docs:** `http://127.0.0.1:5000/docs`
- **Frontend:** `http://localhost:3000`
- **Admin login:** `admin` / `admin123`
