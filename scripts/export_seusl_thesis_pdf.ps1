param(
    [string]$DocxPath = "C:\Users\TechZiz.lk\Desktop\secureaudio pro v2.0\SEUSL_Honours_Thesis_SecureAudio_Trace.docx",
    [string]$PdfPath  = "C:\Users\TechZiz.lk\Desktop\secureaudio pro v2.0\SEUSL_Honours_Thesis_SecureAudio_Trace.pdf"
)

$ErrorActionPreference = "Stop"
$word = $null
$doc  = $null

try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0

    Write-Output "Opening DOCX: $DocxPath"
    $doc = $word.Documents.Open($DocxPath)

    # Tighten built-in Word TOC styles (Times New Roman 10.5pt, compact spacing) so no trailing blank page occurs
    foreach ($sname in @("TOC 1", "TOC 2", "TOC 3")) {
        try {
            $st = $doc.Styles.Item($sname)
            $st.Font.Name = "Times New Roman"
            $st.Font.Size = 10.5
            $st.ParagraphFormat.SpaceBefore = 0
            $st.ParagraphFormat.SpaceAfter = 2
            $st.ParagraphFormat.LineSpacingRule = 0
        } catch {}
    }

    # First pass: repaginate & update all fields, TOCs, LOF, LOT
    $doc.Repaginate()
    foreach ($toc in $doc.TablesOfContents) {
        $toc.Update()
    }
    foreach ($tof in $doc.TablesOfFigures) {
        $tof.Update()
    }
    $doc.Fields.Update() | Out-Null

    # Second pass after TOC pagination settles so every single page number is 100% exact
    $doc.Repaginate()
    foreach ($toc in $doc.TablesOfContents) {
        $toc.Update()
    }
    foreach ($tof in $doc.TablesOfFigures) {
        $tof.Update()
    }
    $doc.Fields.Update() | Out-Null

    # Update footer/header fields in all sections
    foreach ($sec in $doc.Sections) {
        foreach ($ftr in $sec.Footers) {
            $ftr.Range.Fields.Update() | Out-Null
        }
    }

    $doc.Save()
    Write-Output "Updated & saved DOCX with synchronized TOC/LOF/LOT page numbers."

    # 17 = wdExportFormatPDF
    $doc.ExportAsFixedFormat($PdfPath, 17)
    $pages = $doc.ComputeStatistics(2)
    Write-Output "SUCCESS: Exported PDF ($pages pages): $PdfPath"
}
finally {
    if ($doc -ne $null) {
        $doc.Close($false)
        [System.Runtime.Interopservices.Marshal]::ReleaseComObject($doc) | Out-Null
    }
    if ($word -ne $null) {
        $word.Quit()
        [System.Runtime.Interopservices.Marshal]::ReleaseComObject($word) | Out-Null
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
