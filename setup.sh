#!/bin/bash

# Setup script for Intelligent Crash Log Classification System

echo "=== Setting up Intelligent Crash Log Classification System ==="

# Check Python version
echo "Checking Python version..."
python3 --version

if [ $? -ne 0 ]; then
    echo "Error: Python 3.11+ is required"
    exit 1
fi

# Create virtual environment
echo ""
echo "Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo ""
echo "Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo ""
echo "Installing dependencies..."
pip install -r requirements.txt

# Download spaCy model
echo ""
echo "Downloading spaCy language model..."
python -m spacy download en_core_web_sm

# Run tests
echo ""
echo "Running tests to verify installation..."
pytest tests/ -v

# Print success message
echo ""
echo "=== Setup Complete ==="
echo ""
echo "To activate the environment:"
echo "  source venv/bin/activate"
echo ""
echo "To run the example:"
echo "  python example_usage.py"
echo ""
echo "To start the API server:"
echo "  python -m api.server"
echo ""
echo "To run tests:"
echo "  pytest tests/ -v --cov"
echo ""
echo "Optional: Build C++ parser (requires g++ and Eigen):"
echo "  cd parser"
echo "  g++ -std=c++17 -O3 -I/usr/include/eigen3 cpp_parser.cpp -o crash_parser"
echo "  ./crash_parser ../data/crash_logs.txt"
