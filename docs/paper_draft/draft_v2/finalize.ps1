# Exports paper_draft_v2.docx to PDF with Word (document opened read-only, never saved) and
# prints the page and word counts. Run after build_docx.js and postprocess.py.
# Word is made to write the PDF to a fresh temporary file, which is then copied next to the
# .docx: exporting straight over an existing PDF stalled Word on this machine.
# Usage: powershell -File finalize.ps1
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$docx = Join-Path $here 'paper_draft_v2.docx'
$pdf = Join-Path $here 'paper_draft_v2.pdf'
$tmp = Join-Path ([System.IO.Path]::GetTempPath()) ("paper_draft_v2_" + [guid]::NewGuid().ToString('N') + ".pdf")
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
$d = $null
try {
    $d = $word.Documents.Open($docx, $false, $true)
    'pages: ' + $d.ComputeStatistics(2)
    'words: ' + $d.ComputeStatistics(0)
    $d.ExportAsFixedFormat([string]$tmp, 17)
} finally {
    if ($d) { $d.Close($false) }
    $word.Quit()
    [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($word)
}
Copy-Item -LiteralPath $tmp -Destination $pdf -Force
Remove-Item -LiteralPath $tmp -Force
'pdf: ' + $pdf
