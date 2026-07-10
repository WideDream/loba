<#
upload_to_github.ps1
Usage: Run from the project root (C:\Users\USER\salary_manager)

Examples:
  .\upload_to_github.ps1 -RemoteUrl "https://github.com/WideDream/loba.git"
  .\upload_to_github.ps1 -RemoteUrl "git@github.com:WideDream/loba.git" -Branch main
#>
param(
  [string]$RemoteUrl,
  [string]$Branch = 'main',
  [string]$CommitMessage = 'Prepare app for Render deployment'
)

function Ensure-GitAvailable {
  if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Error "Git is not installed or not on PATH. Install Git from https://git-scm.com/ and retry."
    exit 1
  }
}

function Prompt-IfEmpty([string]$name, [string]$value) {
  if (-not $value) {
    $v = Read-Host "Enter $name"
    return $v
  }
  return $value
}

Ensure-GitAvailable

if (-not $RemoteUrl) { $RemoteUrl = Prompt-IfEmpty 'remote URL (e.g. https://github.com/OWNER/REPO.git)' $RemoteUrl }

# Run from current directory
$cwd = Get-Location
Write-Host "Working directory: $cwd"

if (-not (Test-Path .git)) {
  git init
  Write-Host "Initialized new git repository"
}

git add .

# Commit only if there are staged changes
$changes = git diff --cached --name-only
if ($changes) {
  git commit -m "$CommitMessage"
  Write-Host "Created commit: $CommitMessage"
} else {
  Write-Host "No changes to commit."
}

# Add or update remote
$originUrl = git remote get-url origin 2>$null
if ($LASTEXITCODE -ne 0 -or -not $originUrl) {
  git remote add origin $RemoteUrl
  Write-Host "Added remote origin -> $RemoteUrl"
} elseif ($originUrl -ne $RemoteUrl) {
  Write-Host "Remote origin exists with URL: $originUrl"
  $choice = Read-Host "Replace remote origin URL with $RemoteUrl? (y/n)"
  if ($choice -match '^[Yy]') {
    git remote set-url origin $RemoteUrl
    Write-Host "Updated origin URL to $RemoteUrl"
  } else {
    Write-Host "Keeping existing origin URL: $originUrl"
  }
} else {
  Write-Host "Remote origin already set to $RemoteUrl"
}

# Ensure branch exists locally
$localBranchExists = git rev-parse --verify $Branch 2>$null
if ($LASTEXITCODE -ne 0) {
  git branch -M $Branch
} else {
  git checkout $Branch
}

# Push
Write-Host "Pushing to origin/$Branch..."
try {
  git push -u origin $Branch
  Write-Host "Push succeeded."
} catch {
  Write-Error "Push failed. If the remote has existing commits you may need to pull or force-push."
}
