# GitHub Push Script for Multi-Organ Imaging Workbench

$projectDir = "c:\Users\hasin\.vscode\Multi_Organ_Imaging_Workbench"
$ghUsername = "hasinireddy-k"
$repoName = "Multi_organ"

Set-Location $projectDir

Write-Host "🚀 Starting GitHub push process..." -ForegroundColor Green
Write-Host ""

# Check if git is installed
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "❌ Git is not installed. Please install Git first." -ForegroundColor Red
    exit 1
}

# Initialize git if needed
if (-not (Test-Path ".git")) {
    Write-Host "📦 Initializing git repository..." -ForegroundColor Yellow
    git init
    git config user.name "Hasin Ireddy"
    git config user.email "developer@multiorganimagng.local"
}

# Add all files
Write-Host "📝 Adding files..." -ForegroundColor Yellow
git add .

# Commit
Write-Host "💾 Creating commit..." -ForegroundColor Yellow
git commit -m "Initial commit: Multi-Organ Imaging Workbench with Lovable UI - AI diagnostic platform for medical imaging analysis"

# Configure remote
Write-Host "🔗 Configuring GitHub remote..." -ForegroundColor Yellow
$repoUrl = "https://github.com/$ghUsername/$repoName.git"

# Check if remote exists
if (git remote get-url origin 2>$null) {
    Write-Host "Remote already configured: $(git remote get-url origin)" -ForegroundColor Cyan
} else {
    git remote add origin $repoUrl
    Write-Host "Remote added: $repoUrl" -ForegroundColor Cyan
}

Write-Host ""
Write-Host "✅ Git setup complete!" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "1. Make sure you've created the repository on GitHub: https://github.com/new"
Write-Host "   - Owner: $ghUsername"
Write-Host "   - Repository name: $repoName"
Write-Host "   - DO NOT initialize with README, .gitignore, or license"
Write-Host ""
Write-Host "2. Run this command to push (replace TOKEN with your GitHub Personal Access Token):" -ForegroundColor Yellow
Write-Host "   git push -u https://TOKEN@github.com/$ghUsername/$repoName.git main" -ForegroundColor White
Write-Host ""
Write-Host "3. Or if you have SSH configured:" -ForegroundColor Yellow
Write-Host "   git push -u origin main" -ForegroundColor White
