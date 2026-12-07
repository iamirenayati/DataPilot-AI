# Helper script to publish docs/wiki/*.md to GitHub Wiki once Wiki is initialized
$ErrorActionPreference = "Stop"
$wikiUrl = "https://github.com/iamirenayati/DataPilot-AI.wiki.git"
$tmp = Join-Path $env:TEMP "datapilot-ai-wiki-publish"

if (Test-Path $tmp) {
    Remove-Item -Recurse -Force $tmp
}

git clone $wikiUrl $tmp
Copy-Item "docs/wiki/*.md" $tmp -Force
Push-Location $tmp
git add -A
git commit -m "docs: publish DataPilot AI product wiki"
git push origin master
Pop-Location
Remove-Item -Recurse -Force $tmp
Write-Host "Wiki published to https://github.com/iamirenayati/DataPilot-AI/wiki"
