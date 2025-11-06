# 1. Navigate to your folder
cd c:\Scripts\SAP\fiori_search\

# 2. Initialize git if not already initialized
git init

# 3. Create .gitignore to exclude unnecessary files
echo __pycache__/ > .gitignore
echo *.pyc >> .gitignore
echo *.pyo >> .gitignore
echo *.log >> .gitignore
echo logs/*.log >> .gitignore

# 4. Add remote (replace with your actual repo URL)
git remote add origin https://github.com/RafalekS/Fiori_Search.git

# 5. Checkout/create the branch
git checkout -b claude/git-upload-fiori-scripts-011CUqiUZYVRsAKX5YzsRRED

# 6. Stage all files
git add .

# 7. Check what will be committed
git status

# 8. Commit
git commit -m "Upload Fiori Search application files"

# 9. Push to remote
git push -u origin claude/git-upload-fiori-scripts-011CUqiUZYVRsAKX5YzsRRED