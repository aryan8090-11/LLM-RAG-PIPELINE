"""Prepare RAG Pipeline for Render deployment"""

import os
import subprocess
import shutil
from pathlib import Path

def check_git():
    """Check if git is available"""
    try:
        result = subprocess.run(['git', '--version'], capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ Git is available")
            return True
        else:
            print("❌ Git is not available")
            return False
    except FileNotFoundError:
        print("❌ Git is not installed")
        return False

def initialize_git():
    """Initialize git repository"""
    try:
        # Check if already a git repo
        if os.path.exists('.git'):
            print("✅ Git repository already exists")
            return True
        
        # Initialize git
        subprocess.run(['git', 'init'], check=True)
        print("✅ Git repository initialized")
        
        # Create .gitignore
        gitignore_content = """
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
env/
venv/
ENV/
env.bak/
venv.bak/

# Database
*.db
*.sqlite
*.sqlite3

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# Logs
*.log

# Environment variables
.env
.env.local

# Temporary files
*.tmp
*.temp
"""
        
        with open('.gitignore', 'w') as f:
            f.write(gitignore_content.strip())
        
        print("✅ .gitignore created")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to initialize git: {e}")
        return False

def prepare_files():
    """Prepare files for deployment"""
    print("\n🔧 Preparing files for Render deployment...")
    
    # Copy requirements-render.txt to requirements.txt for Render
    if os.path.exists('requirements-render.txt'):
        shutil.copy('requirements-render.txt', 'requirements.txt')
        print("✅ requirements.txt created from requirements-render.txt")
    else:
        print("❌ requirements-render.txt not found")
        return False
    
    # Check essential files
    essential_files = [
        'run_simple.py',
        'requirements.txt',
        'Procfile',
        'render.yaml'
    ]
    
    missing_files = []
    for file in essential_files:
        if os.path.exists(file):
            print(f"✅ {file} exists")
        else:
            print(f"❌ {file} missing")
            missing_files.append(file)
    
    if missing_files:
        print(f"\n❌ Missing files: {missing_files}")
        return False
    
    return True

def create_readme():
    """Create README.md for GitHub"""
    readme_content = """# RAG Pipeline - Document Q&A System

A Retrieval-Augmented Generation (RAG) pipeline that allows users to upload documents and ask questions based on their content.

## 🚀 Live Demo

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy)

## ✨ Features

- 📤 **Document Upload**: Support for PDF, DOCX, TXT, and Markdown files
- ❓ **Question Answering**: Ask questions about your uploaded documents
- 🎯 **Smart Responses**: Intelligent, context-aware answers
- 📱 **Mobile Friendly**: Works on all devices
- 🔒 **Secure**: HTTPS enabled
- 🌐 **Web Interface**: Easy-to-use web UI

## 🎯 Perfect For

- **Resume Analysis**: Upload your resume and ask questions about your background
- **Document Research**: Query your documents for specific information
- **Content Extraction**: Get specific details from uploaded files
- **Personal Assistant**: Your documents become searchable and queryable

## 🛠️ Technology Stack

- **Backend**: FastAPI (Python)
- **Frontend**: HTML/CSS/JavaScript
- **Document Processing**: PyPDF2, python-docx
- **Deployment**: Render

## 🚀 Quick Start

1. **Upload Documents**: Use the web interface to upload your files
2. **Ask Questions**: Type questions about your uploaded content
3. **Get Answers**: Receive intelligent, context-aware responses

## 📋 Example Questions

- "What is my name?"
- "What degree do I have?"
- "What are my technical skills?"
- "What companies have I worked for?"
- "What projects have I completed?"

## 🔧 Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run the application
python run_simple.py

# Access at http://localhost:8000
```

## 📄 License

MIT License - feel free to use and modify!
"""
    
    with open('README.md', 'w', encoding='utf-8') as f:
        f.write(readme_content)
    
    print("✅ README.md created")

def main():
    print("🚀 Preparing RAG Pipeline for Render Deployment")
    print("=" * 60)
    
    # Check current directory
    current_dir = Path.cwd()
    print(f"📁 Current directory: {current_dir}")
    
    # Check if we're in the right directory
    if not os.path.exists('run_simple.py'):
        print("❌ run_simple.py not found. Please run this script from the project directory.")
        return
    
    # Step 1: Check git
    if not check_git():
        print("\n📋 Please install Git first:")
        print("1. Download from: https://git-scm.com/download/windows")
        print("2. Install with default settings")
        print("3. Restart this script")
        return
    
    # Step 2: Prepare files
    if not prepare_files():
        print("\n❌ File preparation failed. Please check the errors above.")
        return
    
    # Step 3: Initialize git
    if not initialize_git():
        print("\n❌ Git initialization failed.")
        return
    
    # Step 4: Create README
    create_readme()
    
    # Step 5: Add files to git
    try:
        subprocess.run(['git', 'add', '.'], check=True)
        subprocess.run(['git', 'commit', '-m', 'Initial commit - RAG Pipeline for Render'], check=True)
        print("✅ Files committed to git")
    except subprocess.CalledProcessError as e:
        print(f"❌ Git commit failed: {e}")
        return
    
    print("\n" + "="*60)
    print("🎉 SUCCESS! Your RAG Pipeline is ready for deployment!")
    print("="*60)
    
    print("\n📋 Next Steps:")
    print("1. Create a GitHub repository:")
    print("   - Go to https://github.com/new")
    print("   - Repository name: 'rag-pipeline'")
    print("   - Make it PUBLIC (required for free Render)")
    print("   - Don't initialize with README")
    
    print("\n2. Push your code to GitHub:")
    print("   git remote add origin https://github.com/YOUR_USERNAME/rag-pipeline.git")
    print("   git branch -M main")
    print("   git push -u origin main")
    
    print("\n3. Deploy to Render:")
    print("   - Go to https://render.com")
    print("   - Click 'New +' → 'Web Service'")
    print("   - Connect your GitHub repository")
    print("   - Use these settings:")
    print("     * Build Command: pip install -r requirements.txt")
    print("     * Start Command: uvicorn run_simple:app --host 0.0.0.0 --port $PORT")
    print("     * Plan: Free")
    
    print("\n4. Your live URL will be: https://your-app-name.onrender.com")
    
    print("\n📖 For detailed instructions, see: RENDER_DEPLOYMENT_GUIDE.md")
    
    print("\n🎯 Ready to deploy! Follow the steps above.")

if __name__ == "__main__":
    main()