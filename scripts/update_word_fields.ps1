param(
    [Parameter(Mandatory = $true)]
    [string]$DocxPath,

    [string]$PdfOutPath = "",

    [switch]$ExportPdf,

    [switch]$UseAsciiTemp,

    [switch]$KillExistingWord,

    [switch]$KeepTemp,

    [ValidateSet("Word.Application", "KWPS.Application", "WPS.Application")]
    [string]$ProgId = "Word.Application",

    [switch]$ReadOnlyExport
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$comType = [type]::GetTypeFromProgID($ProgId)
if (-not $comType) { throw "Unregistered Office interface: $ProgId" }
$serverKey = "Registry::HKEY_CLASSES_ROOT\CLSID\{$($comType.GUID)}\LocalServer32"
$server = (Get-Item -LiteralPath $serverKey).GetValue('')
if (($ProgId -eq 'Word.Application' -and $server -match '[\\/"]k?wps\.exe(?=["\s]|$)') -or
    ($ProgId -ne 'Word.Application' -and $server -match '[\\/"]winword\.exe(?=["\s]|$)')) {
    throw "The COM server for $ProgId belongs to a different application."
}

function Invoke-WordFieldUpdate {
    param(
        [Parameter(Mandatory = $true)]
        [string]$InputDocx,

        [string]$OutputPdf = "",

        [switch]$DoExportPdf
    )

    $resolvedDocx = (Resolve-Path -LiteralPath $InputDocx).Path
    $word = $null
    $doc = $null
    $privateInstance = $false

    function Set-TocTabStops {
        param(
            [Parameter(Mandatory = $true)]
            $Document
        )

        $wdAlignTabRight = 2
        $wdTabLeaderDots = 1
        $contentWidth = $Document.PageSetup.PageWidth - $Document.PageSetup.LeftMargin - $Document.PageSetup.RightMargin
        $tocStyleNames = @("TOC 1", "TOC 2", "TOC 3", "toc 1", "toc 2", "toc 3")

        foreach ($styleName in $tocStyleNames) {
            try {
                $style = $Document.Styles.Item($styleName)
                $style.ParagraphFormat.TabStops.ClearAll()
                $null = $style.ParagraphFormat.TabStops.Add($contentWidth, $wdAlignTabRight, $wdTabLeaderDots)
            }
            catch {
                # Style names vary by Word locale; paragraph-level formatting below is the fallback.
            }
        }

        foreach ($paragraph in $Document.Paragraphs) {
            $styleName = ""
            try { $styleName = [string]$paragraph.Style.NameLocal } catch {}
            if ($styleName -match "^(TOC|toc)\s*[1-3]$") {
                $paragraph.Format.TabStops.ClearAll()
                $null = $paragraph.Format.TabStops.Add($contentWidth, $wdAlignTabRight, $wdTabLeaderDots)
            }
        }
    }

    try {
        $word = New-Object -ComObject $ProgId
        # Some providers reuse an interactive application. Never change it.
        if ($word.Visible -or $word.Documents.Count -ne 0) {
            throw "The provider returned a shared Office instance."
        }
        $privateInstance = $true
        $word.DisplayAlerts = 0
        $security = $word.AutomationSecurity
        try {
            $word.AutomationSecurity = 3
            $doc = $word.Documents.Open($resolvedDocx, $false, [bool]$ReadOnlyExport, $false)
        } finally {
            if ($null -ne $security) { $word.AutomationSecurity = $security }
        }
        if (-not $ReadOnlyExport) {
            foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
            Set-TocTabStops -Document $doc
            foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
            foreach ($tof in $doc.TablesOfFigures) { $tof.Update() }
            $null = $doc.Fields.Update()
            $doc.Save()
        }

        if ($DoExportPdf) {
            if (-not $OutputPdf) {
                $OutputPdf = [System.IO.Path]::ChangeExtension($resolvedDocx, ".pdf")
            }
            try {
                $doc.ExportAsFixedFormat($OutputPdf, 17)
            } catch {
                if ($ProgId -eq "Word.Application" -or (Test-Path -LiteralPath $OutputPdf)) { throw }
                $doc.SaveAs2($OutputPdf, 17)
            }
        }
    }
    finally {
        try {
            if ($null -ne $doc) { $doc.Close($false) }
        } finally {
            if ($privateInstance -and $word.Documents.Count -eq 0 -and -not $word.Visible) {
                $word.Quit()
            }
        }
        [System.GC]::Collect()
        [System.GC]::WaitForPendingFinalizers()
    }

    if (-not $ReadOnlyExport) { Write-Output "Updated fields using $ProgId for: $resolvedDocx" }
    if ($DoExportPdf) {
        Write-Output "Exported PDF to: $OutputPdf"
    }
}

if ($KillExistingWord) {
    throw "Closing unrelated Office processes is unsupported. Use a working copy."
}
if ($ReadOnlyExport -and -not $ExportPdf) { throw "ReadOnlyExport requires ExportPdf." }

$sourceDocx = (Resolve-Path -LiteralPath $DocxPath).Path

if (-not $PdfOutPath -and $ExportPdf) {
    $PdfOutPath = [System.IO.Path]::ChangeExtension($sourceDocx, ".pdf")
}
elseif ($ExportPdf) {
    # Word's working directory can differ from PowerShell's.
    $PdfOutPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($PdfOutPath)
    if ($PdfOutPath -eq $sourceDocx) {
        throw "Choose a PDF destination distinct from the input DOCX."
    }
}

if ($UseAsciiTemp) {
    $workRoot = Join-Path $env:TEMP "docx_report_word_fields"
    $stamp = [guid]::NewGuid().ToString("N")
    $workDir = Join-Path $workRoot $stamp
    New-Item -ItemType Directory -Path $workDir -Force | Out-Null

    $tempDocx = Join-Path $workDir "report.docx"
    $tempPdf = Join-Path $workDir "report.pdf"
    Copy-Item -LiteralPath $sourceDocx -Destination $tempDocx -Force

    Write-Output "Using ASCII temp path: $workDir"
    Invoke-WordFieldUpdate -InputDocx $tempDocx -OutputPdf $tempPdf -DoExportPdf:$ExportPdf

    if (-not $ReadOnlyExport) { Copy-Item -LiteralPath $tempDocx -Destination $sourceDocx -Force }
    if ($ExportPdf) {
        Copy-Item -LiteralPath $tempPdf -Destination $PdfOutPath -Force
    }

    if (-not $KeepTemp) {
        Remove-Item -LiteralPath $workDir -Recurse -Force
    }
}
else {
    Invoke-WordFieldUpdate -InputDocx $sourceDocx -OutputPdf $PdfOutPath -DoExportPdf:$ExportPdf
}
