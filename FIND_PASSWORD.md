# Found Your PostgreSQL Password! 🔑

## Your Password is: `1234`

I found it in your `start-all.ps1` file. Here's how to set it:

### Quick Fix (PowerShell):

```powershell
$env:DATABASE_URL = "postgresql://postgres:1234@localhost:5432/voting_system"
```

### Then Run Deployment:

```powershell
python deploy_contract.py
```

## Alternative: Check if Database Exists

If you get an error that the database doesn't exist, create it:

```powershell
# Connect to PostgreSQL
psql -U postgres

# Then run:
CREATE DATABASE voting_system;
```

## Verify Connection

Test the connection:

```powershell
# Set the URL
$env:DATABASE_URL = "postgresql://postgres:1234@localhost:5432/voting_system"

# Test with Python
python -c "from backend import database; print(f'Found {len(database.list_candidates())} candidates')"
```

## Permanent Solution

To make this permanent, you can:

1. **Add to your PowerShell profile:**
   ```powershell
   # Edit profile
   notepad $PROFILE
   
   # Add this line:
   $env:DATABASE_URL = "postgresql://postgres:1234@localhost:5432/voting_system"
   ```

2. **Or create a `.env` file** (if using python-dotenv):
   ```
   DATABASE_URL=postgresql://postgres:1234@localhost:5432/voting_system
   ```

3. **Or set it in System Environment Variables:**
   - Windows Settings → System → About → Advanced system settings
   - Environment Variables → New
   - Variable: `DATABASE_URL`
   - Value: `postgresql://postgres:1234@localhost:5432/voting_system`

