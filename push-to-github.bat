@echo off
REM GitHub Push Script
REM Navigate to project directory
cd /d c:\Users\hasin\.vscode\Multi_Organ_Imaging_Workbench

REM Initialize git if not already done
if not exist .git (
    echo Initializing git repository...
    git init
)

REM Configure git (if needed)
git config user.name "Hasin Ireddy" 2>nul
git config user.email "your-email@example.com" 2>nul

REM Add all files
echo Adding files to git...
git add .

REM Commit
echo Committing changes...
git commit -m "Initial commit: Multi-Organ Imaging Workbench with Lovable UI"

REM Add remote (replace with your actual repo URL)
REM git remote add origin https://github.com/hasinireddy-k/Multi_organ.git

REM Push to GitHub
echo Ready to push! Run this command with your token:
echo git push -u origin main
echo.
echo Or set authentication token and push:
echo git push -u https://YOUR_TOKEN@github.com/hasinireddy-k/Multi_organ.git main

pause
