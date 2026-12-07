# Test script for Up CESU Home Assistant Integration with Browserless
# This script starts the Docker containers, runs basic tests, and then stops them

Write-Host "=== Up CESU Browserless Integration Test ===" -ForegroundColor Green

# Function to cleanup on exit
function Cleanup {
    Write-Host "Stopping and removing containers..." -ForegroundColor Yellow
    docker-compose down
    Write-Host "Cleanup completed." -ForegroundColor Yellow
}

# Register cleanup function to run on script exit
trap {
    Cleanup
    exit
} EXIT

# Check if Docker is available
if (-not (docker version)) {
    Write-Error "Docker is not available or not running. Please start Docker and try again."
    exit 1
}

# Check if docker-compose is available
if (-not (docker compose version)) {
    Write-Error "Docker Compose is not available. Please install Docker Compose and try again."
    exit 1
}

try {
    Write-Host "Starting Docker containers..." -ForegroundColor Green
    docker-compose up -d
    
    Write-Host "Waiting for services to start (30 seconds)..." -ForegroundColor Yellow
    Start-Sleep -Seconds 30
    
    Write-Host "Checking container status..." -ForegroundColor Green
    docker-compose ps
    
    Write-Host "Checking Home Assistant logs (last 20 lines)..." -ForegroundColor Green
    docker-compose logs --tail=20 homeassistant
    
    Write-Host "Checking Browserless logs (last 20 lines)..." -ForegroundColor Green
    docker-compose logs --tail=20 browserless
    
    Write-Host "Testing HTTP endpoints..." -ForegroundColor Green
    
    # Test if Home Assistant is responding
    try {
        $haResponse = Invoke-WebRequest -Uri "http://localhost:8123/" -UseBasicParsing -TimeoutSec 10
        Write-Host "✓ Home Assistant is responding (Status: $($haResponse.StatusCode))" -ForegroundColor Green
    } catch {
        Write-Warning "Home Assistant is not responding yet or there was an error: $_"
    }
    
    # Test if Browserless is responding
    try {
        $blResponse = Invoke-WebRequest -Uri "http://localhost:3000/" -UseBasicParsing -TimeoutSec 10
        Write-Host "✓ Browserless is responding (Status: $($blResponse.StatusCode))" -ForegroundColor Green
    } catch {
        Write-Warning "Browserless is not responding yet or there was an error: $_"
    }
    
    Write-Host "=== Test completed successfully ===" -ForegroundColor Green
    Write-Host "You can now:" -ForegroundColor Cyan
    Write-Host "1. Open http://localhost:8123 in your browser to access Home Assistant" -ForegroundColor Cyan
    Write-Host "2. Configure the Up CESU integration with your credentials" -ForegroundColor Cyan
    Write-Host "3. The integration will automatically use Browserless at http://browserless:3000" -ForegroundColor Cyan
    Write-Host "" -ForegroundColor Cyan
    Write-Host "To stop the containers manually, run: docker-compose down" -ForegroundColor Cyan
    
    # Keep containers running for manual testing
    Write-Host "Containers will remain running for manual testing." -ForegroundColor Yellow
    Write-Host "Press Ctrl+C to stop the containers and exit." -ForegroundColor Yellow
    
    # Wait for user to press Ctrl+C
    while ($true) {
        Start-Sleep -Seconds 5
    }
    
} catch {
    Write-Error "An error occurred during testing: $_"
    Cleanup
    exit 1
}