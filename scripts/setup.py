#!/usr/bin/env python3
"""Setup script for RAG Pipeline."""

import os
import sys
import subprocess
import argparse
from pathlib import Path


def run_command(command, description):
    """Run a command and handle errors."""
    print(f"Running: {description}")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✓ {description} completed successfully")
        return result.stdout
    except subprocess.CalledProcessError as e:
        print(f"✗ {description} failed: {e.stderr}")
        return None


def setup_environment():
    """Set up the development environment."""
    print("Setting up RAG Pipeline development environment...")
    
    # Create necessary directories
    directories = ["uploads", "vector_store", "logs", "ssl"]
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"✓ Created directory: {directory}")
    
    # Copy environment file
    if not os.path.exists(".env"):
        if os.path.exists(".env.example"):
            import shutil
            shutil.copy(".env.example", ".env")
            print("✓ Created .env file from .env.example")
            print("⚠️  Please update .env file with your API keys and configuration")
        else:
            print("✗ .env.example not found")
    else:
        print("✓ .env file already exists")


def install_dependencies():
    """Install Python dependencies."""
    print("\nInstalling Python dependencies...")
    
    # Upgrade pip
    run_command("python -m pip install --upgrade pip", "Upgrading pip")
    
    # Install requirements
    if os.path.exists("requirements.txt"):
        run_command("pip install -r requirements.txt", "Installing requirements")
    else:
        print("✗ requirements.txt not found")


def setup_database():
    """Set up database migrations."""
    print("\nSetting up database...")
    
    # Initialize Alembic if not already done
    if not os.path.exists("alembic/versions"):
        run_command("alembic init alembic", "Initializing Alembic")
    
    # Create initial migration
    run_command("alembic revision --autogenerate -m 'Initial migration'", "Creating initial migration")
    
    # Run migrations
    run_command("alembic upgrade head", "Running database migrations")


def run_tests():
    """Run the test suite."""
    print("\nRunning tests...")
    run_command("pytest tests/ -v", "Running test suite")


def start_services():
    """Start the services using Docker Compose."""
    print("\nStarting services with Docker Compose...")
    run_command("docker-compose up -d", "Starting Docker services")


def main():
    """Main setup function."""
    parser = argparse.ArgumentParser(description="Setup RAG Pipeline")
    parser.add_argument("--skip-deps", action="store_true", help="Skip dependency installation")
    parser.add_argument("--skip-db", action="store_true", help="Skip database setup")
    parser.add_argument("--skip-tests", action="store_true", help="Skip running tests")
    parser.add_argument("--docker", action="store_true", help="Start with Docker Compose")
    
    args = parser.parse_args()
    
    # Setup environment
    setup_environment()
    
    # Install dependencies
    if not args.skip_deps:
        install_dependencies()
    
    # Setup database
    if not args.skip_db:
        setup_database()
    
    # Run tests
    if not args.skip_tests:
        run_tests()
    
    # Start services with Docker
    if args.docker:
        start_services()
    
    print("\n🎉 Setup completed!")
    print("\nNext steps:")
    print("1. Update your .env file with API keys")
    print("2. Start the application:")
    print("   - With Docker: docker-compose up")
    print("   - Locally: uvicorn app.main:app --reload")
    print("3. Visit http://localhost:8000/docs for API documentation")


if __name__ == "__main__":
    main()