#!/bin/bash

# RAG Pipeline Setup Script
# This script sets up the complete RAG pipeline system

set -e  # Exit on any error

echo "🚀 Setting up RAG Pipeline System..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_info() {
    echo -e "${BLUE}ℹ${NC} $1"
}

# Check if Docker is installed
check_docker() {
    if ! command -v docker &> /dev/null; then
        print_error "Docker is not installed. Please install Docker first."
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        print_error "Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi
    
    print_status "Docker and Docker Compose are installed"
}

# Check if Python is installed
check_python() {
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is not installed. Please install Python 3.9+ first."
        exit 1
    fi
    
    python_version=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1,2)
    required_version="3.9"
    
    if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
        print_error "Python 3.9+ is required. Current version: $python_version"
        exit 1
    fi
    
    print_status "Python $python_version is installed"
}

# Create necessary directories
create_directories() {
    print_info "Creating necessary directories..."
    
    directories=("uploads" "vector_store" "logs" "ssl")
    
    for dir in "${directories[@]}"; do
        mkdir -p "$dir"
        print_status "Created directory: $dir"
    done
}

# Setup environment file
setup_environment() {
    print_info "Setting up environment configuration..."
    
    if [ ! -f ".env" ]; then
        if [ -f ".env.example" ]; then
            cp ".env.example" ".env"
            print_status "Created .env file from .env.example"
            print_warning "Please update .env file with your API keys and configuration"
        else
            print_warning ".env.example not found, creating basic .env file"
            cat > .env << EOF
# Database
DATABASE_URL=postgresql://raguser:ragpassword@localhost:5432/ragdb

# Redis
REDIS_URL=redis://localhost:6379/0

# Celery
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0

# LLM Providers (Add your API keys)
OPENAI_API_KEY=your_openai_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# Application Settings
DEFAULT_LLM_PROVIDER=openai
MAX_DOCUMENTS=20
MAX_PAGES_PER_DOCUMENT=1000
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
EMBEDDING_MODEL=all-MiniLM-L6-v2

# File Upload
UPLOAD_DIR=./uploads
MAX_FILE_SIZE=100MB

# Logging
LOG_LEVEL=INFO
LOG_FILE=./logs/app.log

# Development
DEBUG=false
ENVIRONMENT=development
EOF
            print_status "Created basic .env file"
        fi
    else
        print_status ".env file already exists"
    fi
}

# Install Python dependencies
install_dependencies() {
    print_info "Installing Python dependencies..."
    
    # Check if virtual environment exists
    if [ ! -d "venv" ]; then
        print_info "Creating virtual environment..."
        python3 -m venv venv
        print_status "Virtual environment created"
    fi
    
    # Activate virtual environment
    source venv/bin/activate
    
    # Upgrade pip
    pip install --upgrade pip
    print_status "Pip upgraded"
    
    # Install requirements
    if [ -f "requirements.txt" ]; then
        pip install -r requirements.txt
        print_status "Production dependencies installed"
    else
        print_error "requirements.txt not found"
        exit 1
    fi
    
    # Install development dependencies if requested
    if [ "$1" = "--dev" ] && [ -f "requirements-dev.txt" ]; then
        pip install -r requirements-dev.txt
        print_status "Development dependencies installed"
        
        # Setup pre-commit hooks
        if command -v pre-commit &> /dev/null; then
            pre-commit install
            print_status "Pre-commit hooks installed"
        fi
    fi
}

# Setup database
setup_database() {
    print_info "Setting up database..."
    
    # Start PostgreSQL with Docker if not running locally
    if ! pg_isready -h localhost -p 5432 &> /dev/null; then
        print_info "Starting PostgreSQL with Docker..."
        docker-compose up -d postgres
        
        # Wait for PostgreSQL to be ready
        print_info "Waiting for PostgreSQL to be ready..."
        for i in {1..30}; do
            if pg_isready -h localhost -p 5432 &> /dev/null; then
                break
            fi
            sleep 2
        done
        
        if ! pg_isready -h localhost -p 5432 &> /dev/null; then
            print_error "PostgreSQL failed to start"
            exit 1
        fi
        
        print_status "PostgreSQL is ready"
    else
        print_status "PostgreSQL is already running"
    fi
    
    # Run database migrations
    if command -v alembic &> /dev/null; then
        alembic upgrade head
        print_status "Database migrations completed"
    else
        print_warning "Alembic not found, skipping migrations"
    fi
}

# Build Docker images
build_docker() {
    print_info "Building Docker images..."
    
    docker-compose build
    print_status "Docker images built successfully"
}

# Start services
start_services() {
    print_info "Starting all services..."
    
    docker-compose up -d
    print_status "All services started"
    
    # Wait for services to be ready
    print_info "Waiting for services to be ready..."
    sleep 10
    
    # Check health
    if curl -f http://localhost:8000/health &> /dev/null; then
        print_status "API is healthy and ready"
    else
        print_warning "API health check failed, but services are starting..."
    fi
}

# Run tests
run_tests() {
    print_info "Running tests..."
    
    source venv/bin/activate
    
    if command -v pytest &> /dev/null; then
        pytest tests/ -v --tb=short
        print_status "Tests completed"
    else
        print_warning "pytest not found, skipping tests"
    fi
}

# Display final information
show_completion_info() {
    echo ""
    echo "🎉 RAG Pipeline setup completed successfully!"
    echo ""
    echo "📋 Next steps:"
    echo "1. Update your .env file with API keys:"
    echo "   - OPENAI_API_KEY=your_openai_key"
    echo "   - GEMINI_API_KEY=your_gemini_key"
    echo "   - ANTHROPIC_API_KEY=your_anthropic_key"
    echo ""
    echo "2. Access the application:"
    echo "   - API Documentation: http://localhost:8000/docs"
    echo "   - Health Check: http://localhost:8000/health"
    echo "   - System Status: http://localhost:8000/api/v1/status"
    echo ""
    echo "3. Useful commands:"
    echo "   - View logs: docker-compose logs -f"
    echo "   - Stop services: docker-compose down"
    echo "   - Restart services: docker-compose restart"
    echo "   - Run tests: pytest"
    echo ""
    echo "4. For development:"
    echo "   - Activate venv: source venv/bin/activate"
    echo "   - Start dev server: uvicorn app.main:app --reload"
    echo "   - Start worker: celery -A app.celery_app worker --loglevel=info"
    echo ""
    echo "📚 Documentation: Check README.md for detailed usage instructions"
    echo ""
}

# Main setup function
main() {
    echo "🔧 RAG Pipeline Setup Script"
    echo "=============================="
    echo ""
    
    # Parse arguments
    DEV_MODE=false
    SKIP_TESTS=false
    DOCKER_ONLY=false
    
    while [[ $# -gt 0 ]]; do
        case $1 in
            --dev)
                DEV_MODE=true
                shift
                ;;
            --skip-tests)
                SKIP_TESTS=true
                shift
                ;;
            --docker-only)
                DOCKER_ONLY=true
                shift
                ;;
            --help)
                echo "Usage: $0 [OPTIONS]"
                echo ""
                echo "Options:"
                echo "  --dev         Install development dependencies"
                echo "  --skip-tests  Skip running tests"
                echo "  --docker-only Only setup Docker services"
                echo "  --help        Show this help message"
                echo ""
                exit 0
                ;;
            *)
                print_error "Unknown option: $1"
                exit 1
                ;;
        esac
    done
    
    # Run setup steps
    check_docker
    
    if [ "$DOCKER_ONLY" = false ]; then
        check_python
        create_directories
        setup_environment
        
        if [ "$DEV_MODE" = true ]; then
            install_dependencies --dev
        else
            install_dependencies
        fi
        
        setup_database
    fi
    
    build_docker
    start_services
    
    if [ "$DOCKER_ONLY" = false ] && [ "$SKIP_TESTS" = false ]; then
        run_tests
    fi
    
    show_completion_info
}

# Run main function with all arguments
main "$@"