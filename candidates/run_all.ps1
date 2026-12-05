# Run every candidate on both test videos. Outputs go to out/<video>.<candidate>.json.
# Run from repo root: powershell -File candidates/run_all.ps1
$ErrorActionPreference = "Continue"
$root = Split-Path $PSScriptRoot -Parent
$videos = @{ benzi = "V_Lf2Jgoljg"; hinton = "JVuSYB9iqwo" }
# name -> extra args per video (language hints where the tool takes one)
$asr = [ordered]@{
    "qwen3-asr"    = @{ benzi = @(); hinton = @("English") }
    "sensevoice"   = @{ benzi = @("auto"); hinton = @("en") }
    "firered-asr2" = @{ benzi = @(); hinton = @() }
}
$diar = @("pyannote-community1", "diarizen", "sortformer")
$short = @{ "qwen3-asr" = "qwen3"; "sensevoice" = "sensevoice"; "firered-asr2" = "firered";
            "pyannote-community1" = "community1"; "diarizen" = "diarizen"; "sortformer" = "sortformer" }

foreach ($v in $videos.Keys) {
    $wav = "$root/data/$($videos[$v]).wav"
    foreach ($c in @($asr.Keys) + $diar) {
        $out = "$root/out/$v.$($short[$c]).json"
        if (Test-Path $out) { "skip $out"; continue }
        # @() keeps a one-item list an array; otherwise splatting "English" passes "E"
        $extra = @(if ($asr.Contains($c)) { $asr[$c][$v] })
        Push-Location "$root/candidates/$c"
        uv run python run.py $wav $out @extra 2>&1 | Select-Object -Last 1
        Pop-Location
    }
}
