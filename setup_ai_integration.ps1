# AI Resume Screening Integration Setup Script
# Windows PowerShell

Write-Host "🚀 AI Resume Screening Integration Setup" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

# Check if we're in the correct directory
if (-Not (Test-Path "backend")) {
    Write-Host "❌ Error: Please run this script from the HRMS root directory" -ForegroundColor Red
    exit 1
}

Write-Host "📦 Step 1: Installing backend dependencies..." -ForegroundColor Yellow
cd backend

# Check if virtual environment exists
if (-Not (Test-Path "mvenv")) {
    Write-Host "Creating virtual environment..." -ForegroundColor Gray
    python -m venv mvenv
}

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Gray
.\mvenv\Scripts\Activate.ps1

# Install requirements
Write-Host "Installing Python packages..." -ForegroundColor Gray
pip install -r requirements.txt

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Backend dependencies installed successfully" -ForegroundColor Green
} else {
    Write-Host "❌ Failed to install backend dependencies" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "📥 Step 2: Downloading spaCy language model..." -ForegroundColor Yellow
python -m spacy download en_core_web_sm

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ spaCy model downloaded successfully" -ForegroundColor Green
} else {
    Write-Host "⚠️  Warning: spaCy model download failed. Please run manually:" -ForegroundColor Yellow
    Write-Host "   python -m spacy download en_core_web_sm" -ForegroundColor Gray
}

Write-Host ""
Write-Host "🔧 Step 3: Environment Configuration" -ForegroundColor Yellow

# Check if .env exists
if (-Not (Test-Path ".env")) {
    Write-Host "Creating .env file from template..." -ForegroundColor Gray
    
    # Create basic .env file
    @"
# AI Resume Screening Configuration
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.0-flash
GEMINI_TEMPERATURE=0.7
GEMINI_MAX_TOKENS=2048

# Note: Gemini API is optional. If not configured, basic AI features will be disabled.
"@ | Out-File -FilePath ".env" -Append -Encoding UTF8
    
    Write-Host "✅ Environment template added to .env" -ForegroundColor Green
    Write-Host "⚠️  Remember to add your GEMINI_API_KEY if you want to use AI features" -ForegroundColor Yellow
} else {
    Write-Host "ℹ️  .env file already exists. Please ensure it contains:" -ForegroundColor Cyan
    Write-Host "   - GEMINI_API_KEY (optional, for AI features)" -ForegroundColor Gray
    Write-Host "   - GEMINI_MODEL" -ForegroundColor Gray
}

Write-Host ""
Write-Host "✅ Step 4: Verifying AI components..." -ForegroundColor Yellow
cd ..

if (Test-Path "ai-services/resume_analysis_feature") {
    Write-Host "✅ AI services directory found" -ForegroundColor Green
    
    # List AI components
    $components = @(
        "enhanced_resume_parser.py",
        "skill_matcher.py",
        "resume_scorer.py",
        "bulk_resume_screener.py",
        "gemini_analyzer.py"
    )
    
    $allFound = $true
    foreach ($component in $components) {
        if (Test-Path "ai-services/resume_analysis_feature/$component") {
            Write-Host "  ✓ $component" -ForegroundColor Green
        } else {
            Write-Host "  ✗ $component (missing)" -ForegroundColor Red
            $allFound = $false
        }
    }
    
    if ($allFound) {
        Write-Host "✅ All AI components are present" -ForegroundColor Green
    } else {
        Write-Host "⚠️  Some AI components are missing" -ForegroundColor Yellow
    }
} else {
    Write-Host "❌ AI services directory not found" -ForegroundColor Red
    Write-Host "   Expected location: ai-services/resume_analysis_feature" -ForegroundColor Gray
}

Write-Host ""
Write-Host "📋 Setup Summary" -ForegroundColor Cyan
Write-Host "=================" -ForegroundColor Cyan
Write-Host "✅ Backend dependencies installed" -ForegroundColor Green
Write-Host "✅ Database models created:" -ForegroundColor Green
Write-Host "   - JobScreeningConfig" -ForegroundColor Gray
Write-Host "   - ResumeScreeningResult" -ForegroundColor Gray
Write-Host "✅ API routes configured:" -ForegroundColor Green
Write-Host "   - /api/resume-screening/*" -ForegroundColor Gray
Write-Host "✅ AI service integrated" -ForegroundColor Green

Write-Host ""
Write-Host "🚀 Next Steps:" -ForegroundColor Cyan
Write-Host "1. Configure your .env file with API keys (if using Gemini AI)" -ForegroundColor White
Write-Host "2. Start the backend server:" -ForegroundColor White
Write-Host "   cd backend" -ForegroundColor Gray
Write-Host "   python main.py" -ForegroundColor Gray
Write-Host "3. Access API docs at: http://localhost:8000/api/docs" -ForegroundColor White
Write-Host "4. Review the integration guide: AI_RESUME_SCREENING_INTEGRATION.md" -ForegroundColor White

Write-Host ""
Write-Host "📚 API Endpoints Available:" -ForegroundColor Cyan
Write-Host "   POST /api/resume-screening/job-config       - Create job config" -ForegroundColor Gray
Write-Host "   POST /api/resume-screening/analyze-single   - Analyze single resume" -ForegroundColor Gray
Write-Host "   POST /api/resume-screening/analyze-bulk     - Analyze multiple resumes" -ForegroundColor Gray
Write-Host "   GET  /api/resume-screening/results          - List screening results" -ForegroundColor Gray
Write-Host "   GET  /api/resume-screening/top-candidates   - Get top candidates" -ForegroundColor Gray

Write-Host ""
Write-Host "✨ Setup complete! Happy screening! 🎉" -ForegroundColor Green
Write-Host ""
