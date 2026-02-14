# Script to deploy and configure the VotingWithFace smart contract
# This script helps you set up the smart contract for the voting system

Write-Host "=== Smart Contract Setup ===" -ForegroundColor Cyan
Write-Host ""

# Check if contract is already deployed
$existingAddress = $env:CONTRACT_ADDRESS

if ($existingAddress) {
    Write-Host "Found existing contract address: $existingAddress" -ForegroundColor Yellow
    $useExisting = Read-Host "Do you want to use this existing contract? (y/n)"
    if ($useExisting -eq "y" -or $useExisting -eq "Y") {
        Write-Host "Using existing contract address: $existingAddress" -ForegroundColor Green
        $contractAddress = $existingAddress
        $deployNew = $false
    } else {
        $deployNew = $true
    }
} else {
    $deployNew = $true
}

if ($deployNew) {
    Write-Host ""
    Write-Host "To deploy a new contract, you need:" -ForegroundColor Yellow
    Write-Host "  1. Private key with ETH for gas fees" -ForegroundColor Yellow
    Write-Host "  2. List of candidate names" -ForegroundColor Yellow
    Write-Host ""
    $deployChoice = Read-Host "Do you want to deploy a new contract now? (y/n)"
    
    if ($deployChoice -eq "y" -or $deployChoice -eq "Y") {
        # Get private key (use default if user just presses Enter)
        Write-Host ""
        Write-Host "Enter your private key (with 0x prefix) or press Enter to use default:" -ForegroundColor Cyan
        $privateKeyInput = Read-Host
        
        if ([string]::IsNullOrWhiteSpace($privateKeyInput)) {
            # Use default private key
            $privateKeyPlain = "0x3dd2bf36e52dbf10f2db8f2488d5d3676c4ed57b16e6d0427c7d2ccb23319f72"
            Write-Host "Using default private key" -ForegroundColor Gray
        } else {
            $privateKeyPlain = $privateKeyInput
        }
        
        # Get candidate names
        Write-Host ""
        Write-Host "Enter candidate names (comma-separated):" -ForegroundColor Cyan
        Write-Host "Example: Alice Johnson, Bob Smith, Carol Williams" -ForegroundColor Gray
        $candidatesInput = Read-Host
        $candidateNames = $candidatesInput -split "," | ForEach-Object { $_.Trim() }
        
        Write-Host ""
        Write-Host "Deploying contract..." -ForegroundColor Green
        
        # Create a Python script to deploy
        $deployScript = @"
from backend.deploy_contract import deploy_voting_contract

candidate_names = $($candidateNames | ConvertTo-Json)
result = deploy_voting_contract(
    candidate_names=candidate_names,
    private_key="$privateKeyPlain",
    rpc_url="https://eth-mainnet.g.alchemy.com/v2/NhRUp1GHwvckeUzedD6I3"
)

print(f"\n✅ Contract deployed successfully!")
print(f"Contract Address: {result['contract_address']}")
print(f"\nSet this environment variable:")
print(f"`$env:CONTRACT_ADDRESS = \"{result['contract_address']}\"")
"@
        
        $deployScript | Out-File -FilePath "temp_deploy.py" -Encoding UTF8
        
        python temp_deploy.py
        $contractAddress = (python -c "from backend.deploy_contract import deploy_voting_contract; import sys; result = deploy_voting_contract(['$($candidateNames[0])'], '$privateKeyPlain', 'https://eth-mainnet.g.alchemy.com/v2/NhRUp1GHwvckeUzedD6I3'); print(result['contract_address'])")
        
        Remove-Item "temp_deploy.py" -ErrorAction SilentlyContinue
        
        Write-Host ""
        Write-Host "✅ Contract deployed! Address: $contractAddress" -ForegroundColor Green
    } else {
        Write-Host ""
        Write-Host "You can deploy later using:" -ForegroundColor Yellow
        Write-Host "  python backend/deploy_contract.py" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "Or configure an existing contract address:" -ForegroundColor Yellow
        $contractAddress = Read-Host "Enter contract address"
    }
} else {
    $contractAddress = $existingAddress
}

# Set environment variables
if ($contractAddress) {
    Write-Host ""
    Write-Host "Setting environment variables..." -ForegroundColor Green
    
    # Set contract address
    $env:CONTRACT_ADDRESS = $contractAddress
    Write-Host "  ✓ CONTRACT_ADDRESS = $contractAddress" -ForegroundColor Green
    
    # Set ABI path (deploy script saves it automatically)
    $abiPath = (Resolve-Path "contracts\VotingWithFace.abi.json" -ErrorAction SilentlyContinue)
    if ($abiPath) {
        $env:CONTRACT_ABI_PATH = $abiPath.Path
        Write-Host "  ✓ CONTRACT_ABI_PATH = $($abiPath.Path)" -ForegroundColor Green
    } else {
        Write-Host "  ⚠ ABI file not found. Make sure contract is deployed." -ForegroundColor Yellow
    }
    
    # Ask about private key
    Write-Host ""
    $setPrivateKey = Read-Host "Do you want to set a private key for voting transactions? (y/n, or press Enter to use default)"
    if ($setPrivateKey -eq "y" -or $setPrivateKey -eq "Y" -or [string]::IsNullOrWhiteSpace($setPrivateKey)) {
        if ([string]::IsNullOrWhiteSpace($setPrivateKey)) {
            # Use default private key
            $privateKeyPlain = "0x3dd2bf36e52dbf10f2db8f2488d5d3676c4ed57b16e6d0427c7d2ccb23319f72"
            Write-Host "Using default private key" -ForegroundColor Gray
        } else {
            Write-Host "Enter private key (with 0x prefix):" -ForegroundColor Cyan
            $privateKey = Read-Host -AsSecureString
            $BSTR = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($privateKey)
            $privateKeyPlain = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($BSTR)
            [System.Runtime.InteropServices.Marshal]::ZeroFreeBSTR($BSTR)
        }
        $env:PRIVATE_KEY = $privateKeyPlain
        Write-Host "  ✓ PRIVATE_KEY set" -ForegroundColor Green
    }
    
    Write-Host ""
    Write-Host "✅ Configuration complete!" -ForegroundColor Green
    Write-Host ""
    Write-Host "To make these settings permanent, add them to your start script or set them in your PowerShell profile." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Current settings (for this session):" -ForegroundColor Cyan
    Write-Host "  CONTRACT_ADDRESS = $env:CONTRACT_ADDRESS"
    if ($env:CONTRACT_ABI_PATH) {
        Write-Host "  CONTRACT_ABI_PATH = $env:CONTRACT_ABI_PATH"
    }
    if ($env:PRIVATE_KEY) {
        Write-Host "  PRIVATE_KEY = (set)"
    }
} else {
    Write-Host ""
    Write-Host "⚠ No contract address configured." -ForegroundColor Yellow
    Write-Host "Set CONTRACT_ADDRESS environment variable or run this script again." -ForegroundColor Yellow
}

