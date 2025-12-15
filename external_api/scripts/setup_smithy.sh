#!/bin/bash

# Setup script for Smithy CLI installation
# This script installs the Smithy CLI tool for generating OpenAPI documentation

set -e

echo "Setting up Smithy CLI for External API documentation generation..."

# Check if Java is installed (required for Smithy CLI)
if ! command -v java &> /dev/null; then
    echo "Java is required for Smithy CLI but not found."
    echo "Please install Java 11 or later:"
    echo "  - macOS: brew install openjdk@11"
    echo "  - Ubuntu: sudo apt-get install openjdk-11-jdk"
    echo "  - CentOS/RHEL: sudo yum install java-11-openjdk-devel"
    exit 1
fi

echo "Java found: $(java -version 2>&1 | head -n 1)"

# Check if Smithy CLI is already installed
if command -v smithy &> /dev/null; then
    echo "Smithy CLI is already installed: $(smithy --version)"
    exit 0
fi

# Determine the installation method based on the OS
if [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS - use Homebrew if available
    if command -v brew &> /dev/null; then
        echo "Installing Smithy CLI via Homebrew..."
        brew tap aws/tap
        brew install smithy-cli
    else
        echo "Homebrew not found. Please install Smithy CLI manually:"
        echo "1. Download from: https://github.com/awslabs/smithy/releases"
        echo "2. Extract and add to PATH"
        exit 1
    fi
elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
    # Linux - download and install manually
    echo "Installing Smithy CLI for Linux..."
    
    # Create temporary directory
    TEMP_DIR=$(mktemp -d)
    cd "$TEMP_DIR"
    
    # Download latest Smithy CLI
    SMITHY_VERSION="1.42.0"  # Update this to the latest version
    SMITHY_URL="https://github.com/awslabs/smithy/releases/download/${SMITHY_VERSION}/smithy-cli-${SMITHY_VERSION}.tar.gz"
    
    echo "Downloading Smithy CLI ${SMITHY_VERSION}..."
    curl -L -o smithy-cli.tar.gz "$SMITHY_URL"
    
    # Extract
    tar -xzf smithy-cli.tar.gz
    
    # Install to /usr/local/bin (requires sudo)
    echo "Installing to /usr/local/bin (requires sudo)..."
    sudo mkdir -p /usr/local/smithy
    sudo cp -r smithy-cli-${SMITHY_VERSION}/* /usr/local/smithy/
    sudo ln -sf /usr/local/smithy/bin/smithy /usr/local/bin/smithy
    
    # Cleanup
    cd /
    rm -rf "$TEMP_DIR"
    
    echo "Smithy CLI installed successfully"
else
    echo "Unsupported operating system: $OSTYPE"
    echo "Please install Smithy CLI manually from: https://github.com/awslabs/smithy/releases"
    exit 1
fi

# Verify installation
if command -v smithy &> /dev/null; then
    echo "✅ Smithy CLI installation successful!"
    echo "Version: $(smithy --version)"
    
    # Test build
    echo "Testing Smithy build..."
    cd "$(dirname "$0")/.."  # Go to external_api directory
    
    if [ -f "smithy-build.json" ] && [ -d "smithy" ]; then
        smithy build
        echo "✅ Smithy build test successful!"
    else
        echo "⚠️  Smithy files not found. Build test skipped."
    fi
else
    echo "❌ Smithy CLI installation failed"
    exit 1
fi

echo ""
echo "Smithy CLI setup complete!"
echo ""
echo "Usage:"
echo "  smithy build                    # Generate OpenAPI from Smithy IDL"
echo "  smithy validate                 # Validate Smithy models"
echo "  smithy --help                   # Show help"
echo ""
echo "The External API will automatically use Smithy-generated documentation"
echo "when available, or fall back to built-in documentation otherwise."