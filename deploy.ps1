# Quick deployment script for VotingWithFace smart contract

Write-Host "=== VotingWithFace Contract Deployment ===" -ForegroundColor Cyan
Write-Host ""

# Set your private key
$env:PRIVATE_KEY = "0x3dd2bf36e52dbf10f2db8f2488d5d3676c4ed57b16e6d0427c7d2ccb23319f72"
Write-Host "✓ Private key set" -ForegroundColor Green

# Verify it's set (without showing the full key)
if ($env:PRIVATE_KEY) {
    $keyPreview = $env:PRIVATE_KEY.Substring(0, 10) + "..."
    Write-Host "  Key preview: $keyPreview" -ForegroundColor Gray
}

Write-Host ""
Write-Host "Starting deployment..." -ForegroundColor Yellow
Write-Host ""

# Run the deployment script
cd backend
python deploy_contract.py

