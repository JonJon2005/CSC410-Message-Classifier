$ErrorActionPreference = 'Stop'

if ($env:OS -ne 'Windows_NT') {
    throw 'Run setup-demo.ps1 on Windows. On macOS, use setup-demo.sh.'
}

Push-Location -LiteralPath $PSScriptRoot
try {
    if (!(Test-Path -LiteralPath 'local_gui.py' -PathType Leaf) -or
        !(Test-Path -LiteralPath 'main model version/weighted_dictionary.json' -PathType Leaf)) {
        throw 'Download and extract the full project before running this script.'
    }

    $python = Get-Command py -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    $pythonArgs = @()
    if ($python) {
        $pythonArgs = @('-3')
    } else {
        $python = Get-Command python -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    }
    if (!$python) {
        throw 'Install Python 3.9 or newer from https://www.python.org/downloads/ and rerun this script.'
    }
    & $python.Source @pythonArgs -c 'import sys; sys.exit(sys.version_info < (3, 9))'
    if ($LASTEXITCODE -ne 0) {
        throw 'Python 3.9 or newer is required. Check your Python installation and try again.'
    }

    if (!(Get-Command ollama -CommandType Application -ErrorAction SilentlyContinue)) {
        $ollamaDir = Join-Path $env:LOCALAPPDATA 'Programs\Ollama'
        $ollamaExe = Join-Path $ollamaDir 'ollama.exe'
        if (!(Test-Path -LiteralPath $ollamaExe -PathType Leaf)) {
            $installer = Join-Path ([System.IO.Path]::GetTempPath()) "OllamaSetup-$([guid]::NewGuid()).exe"
            try {
                Write-Host 'Downloading Ollama from ollama.com. Follow any prompts in the installer.'
                Invoke-WebRequest -UseBasicParsing -Uri 'https://ollama.com/download/OllamaSetup.exe' -OutFile $installer
                $signature = Get-AuthenticodeSignature -LiteralPath $installer
                if ($signature.Status -ne 'Valid') {
                    throw "Ollama installer signature verification failed ($($signature.Status))."
                }
                $setup = Start-Process -FilePath $installer -Wait -PassThru
                if ($setup.ExitCode -ne 0) {
                    throw "Ollama installation failed with exit code $($setup.ExitCode)."
                }
            } finally {
                Remove-Item -LiteralPath $installer -Force -ErrorAction SilentlyContinue
            }
        }

        if (!(Test-Path -LiteralPath $ollamaExe -PathType Leaf)) {
            throw 'Ollama was not found in its default location. Open a new PowerShell window and rerun this script.'
        }
        $env:Path = "$ollamaDir;$env:Path"
    }

    & $python.Source @pythonArgs local_gui.py --setup-ollama
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
