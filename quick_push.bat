@echo off
cd /d C:\Users\hasin\.vscode\Multi_Organ_Imaging_Workbench

echo Initializing git...
git init

echo Adding all files...
git add .

echo Committing...
git commit -m "Initial commit: Multi-Organ Imaging Workbench with Lovable UI and 3D reconstruction"

echo Setting main branch...
git branch -M main

echo.
echo ✓ Git setup complete!
echo.
echo Your GitHub token (replace TOKEN):
echo git remote add origin https://TOKEN@github.com/hasinireddy-k/Multi_organ.git
echo git push -u origin main

pause
