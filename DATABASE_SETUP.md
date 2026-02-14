# Database Setup Guide

## Quick Fix for Database Connection Error

If you're getting a "password authentication failed" error, you need to set the correct `DATABASE_URL` environment variable.

### For PowerShell (Windows):

```powershell
# Set DATABASE_URL with your actual credentials
$env:DATABASE_URL = "postgresql://postgres:YOUR_PASSWORD@localhost:5432/voting_system"

# Replace:
# - postgres: your PostgreSQL username
# - YOUR_PASSWORD: your actual PostgreSQL password
# - voting_system: your database name
```

### For Bash/Linux/Mac:

```bash
export DATABASE_URL="postgresql://postgres:YOUR_PASSWORD@localhost:5432/voting_system"
```

### Example:

If your PostgreSQL:
- Username: `postgres`
- Password: `mypassword123`
- Database: `voting_system`
- Host: `localhost`
- Port: `5432`

Then set:
```powershell
$env:DATABASE_URL = "postgresql://postgres:mypassword123@localhost:5432/voting_system"
```

## Check Your Current Database URL

The script will show a masked version of your DATABASE_URL. Check if it's correct.

## Verify Database Connection

You can test the connection with:

```python
from backend import database
candidates = database.list_candidates()
print(f"Found {len(candidates)} candidates")
```

## Common Issues

### 1. Wrong Password
- Make sure the password in DATABASE_URL matches your PostgreSQL password
- Check for special characters that might need URL encoding

### 2. Database Doesn't Exist
- Create the database: `CREATE DATABASE voting_system;`
- Or change the database name in DATABASE_URL

### 3. PostgreSQL Not Running
- Start PostgreSQL service
- Check if it's running on port 5432

### 4. Wrong Username
- Default is `postgres`, but you might have a different username
- Update DATABASE_URL with your actual username

## Alternative: Use Hardcoded Candidates (Temporary)

If you want to deploy without database connection, you can temporarily modify `deploy_contract.py` to use hardcoded candidates, but the current version requires database connection.

## Permanent Solution

Set DATABASE_URL in your system environment variables or create a `.env` file (if using python-dotenv).

