# Quick Setup Guide for Smart Contract

The server is running but the smart contract needs to be configured. Here are your options:

## Option 1: Deploy a New Contract (Recommended for Testing)

### Step 1: Deploy the Contract

Run the deployment script:

```powershell
python backend/deploy_contract.py
```

**Before running, edit the script to set:**
1. Your private key (line ~324: `YOUR_PRIVATE_KEY`)
2. Candidate names (line ~320: modify the `candidate_names` list)

Or set via environment variable:
```powershell
$env:PRIVATE_KEY = "0xYourPrivateKeyHere"
python backend/deploy_contract.py
```

**The script will:**
- Compile the contract
- Deploy to Ethereum
- Save the ABI to `contracts/VotingWithFace.abi.json`
- Print the contract address

### Step 2: Configure Environment Variables

After deployment, set the contract address:

```powershell
$env:CONTRACT_ADDRESS = "0xYourDeployedContractAddress"
$env:PRIVATE_KEY = "0xYourPrivateKey"  # Optional, needed for voting
```

The ABI path is automatically detected from `contracts/VotingWithFace.abi.json`.

### Step 3: Restart the Server

Restart your FastAPI server to load the new configuration.

---

## Option 2: Use an Existing Contract

If you already have a deployed contract:

### Step 1: Set Environment Variables

```powershell
$env:CONTRACT_ADDRESS = "0xYourExistingContractAddress"
$env:CONTRACT_ABI_PATH = "path/to/your/contract.abi.json"  # Or leave empty if using default location
$env:PRIVATE_KEY = "0xYourPrivateKey"  # Optional
```

### Step 2: Ensure ABI File Exists

Make sure you have the ABI JSON file. If you have it from deployment, save it to:
```
contracts/VotingWithFace.abi.json
```

Or set `CONTRACT_ABI_PATH` to point to your ABI file location.

---

## Option 3: Quick Test Setup (Read-Only)

If you just want to test the read-only endpoints (get voter, get candidate) without deploying:

1. You can skip configuration for now - those endpoints will return an error
2. Or set up a test contract on a testnet (Sepolia, Goerli, etc.)

---

## Verify Configuration

After setting environment variables, restart the server and check the startup logs. You should see:

```
✓ Smart contract initialized successfully at 0x...
```

Instead of the warning message.

---

## Making Configuration Permanent

To make these settings permanent, you can:

1. **Add to start-all.ps1**: Edit the script to include the environment variables
2. **Use .env file**: Create a `.env` file (but you'll need python-dotenv package)
3. **PowerShell Profile**: Add to your PowerShell profile for persistence

---

## Example: Adding to start-all.ps1

Edit `start-all.ps1` and add before starting the backend:

```powershell
# Smart Contract Configuration
$env:CONTRACT_ADDRESS = "0xYourContractAddress"
$env:PRIVATE_KEY = "0xYourPrivateKey"
```

---

## Need Help?

- Check `backend/CONTRACT_SETUP.md` for detailed documentation
- Review deployment logs for any errors
- Ensure you have ETH in your account for gas fees (mainnet) or test ETH (testnet)

