# PowerShell script to automate git workflow
# Creates checkpoint, merges to live-demo, and creates new timestamped branch

param(
    [string]$commitMessage = ""
)

# Add all changes
git add -A

# Default commit message with timestamp + current branch
if ([string]::IsNullOrEmpty($commitMessage)) {
    $timestamp = Get-Date -Format "yy-MM-dd HH:mm:ss"
    $currentBranch = git rev-parse --abbrev-ref HEAD
    $commitMessage = "checkpoint: $timestamp $currentBranch"
}

# Commit changes
Write-Host "Committing changes..." -ForegroundColor Green
git commit -m $commitMessage

# Get the current branch name
$currentBranch = git rev-parse --abbrev-ref HEAD

# Checkout feature/ui_agent and merge
Write-Host "Switching to feature/ui_agent and merging..." -ForegroundColor Cyan
git checkout feature/ui_agent
git merge $currentBranch
git push origin feature/ui_agent

# Create a new branch with timestamp format: YY-MMd-HHMM
$newBranch = Get-Date -Format "yy-MMdd-HHmm"

Write-Host "Creating new branch: $newBranch" -ForegroundColor Green
git branch $newBranch
git checkout $newBranch

Write-Host "Checkpoint complete! Now on branch: $newBranch" -ForegroundColor Cyan
