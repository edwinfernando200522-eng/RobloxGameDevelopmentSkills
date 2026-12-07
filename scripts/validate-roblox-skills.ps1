$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$skillFiles = Get-ChildItem -LiteralPath (Join-Path $root 'skills') -Recurse -Filter 'SKILL.md' -File
$errors = [System.Collections.Generic.List[string]]::new()
$names = @{}

foreach ($file in $skillFiles) {
    $text = Get-Content -LiteralPath $file.FullName -Raw
    if (-not $text.StartsWith('---')) { $errors.Add("$($file.FullName): missing YAML frontmatter") ; continue }
    if ($text -notmatch '(?m)^name:\s*[^\r\n]+') { $errors.Add("$($file.FullName): missing name") }
    if ($text -notmatch '(?m)^description:\s*') { $errors.Add("$($file.FullName): missing description") }
    $match = [regex]::Match($text, '(?m)^name:\s*(.+)$')
    if ($match.Success) {
        $name = $match.Groups[1].Value.Trim().Trim("'").Trim('"')
        if ($names.ContainsKey($name)) { $errors.Add("duplicate skill name '$name': $($names[$name]) and $($file.FullName)") }
        else { $names[$name] = $file.FullName }
        if ($name -notmatch '^[a-z0-9]+(?:-[a-z0-9]+)*$') { $errors.Add("$($file.FullName): invalid skill name '$name'") }
    }
}

$canonical = Join-Path $root 'skills'
foreach ($wrapper in @((Join-Path $root '.agents\skills'), (Join-Path $root '.claude\skills'))) {
    if (-not (Test-Path $wrapper)) { $errors.Add("missing wrapper root: $wrapper"); continue }
    foreach ($dir in Get-ChildItem -LiteralPath $wrapper -Directory) {
        $entry = Join-Path $dir.FullName 'SKILL.md'
        if (-not (Test-Path $entry)) { $errors.Add("missing wrapper entrypoint: $entry") }
        else {
            $wrapperText = Get-Content -LiteralPath $entry -Raw
            if ($wrapperText -notmatch 'skills/') { $errors.Add("wrapper does not point to canonical skill: $entry") }
            $canonicalEntry = Join-Path $canonical "$($dir.Name)\SKILL.md"
            if (-not (Test-Path $canonicalEntry)) { $errors.Add("wrapper has no canonical counterpart: $entry") }
        }
    }
}

if ($errors.Count -gt 0) { $errors | ForEach-Object { Write-Error $_ }; exit 1 }
Write-Output "Validated $($skillFiles.Count) SKILL.md files and $($names.Count) unique skill names."

