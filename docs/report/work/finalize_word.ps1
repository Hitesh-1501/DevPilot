$ErrorActionPreference = 'Stop'
$reportDocxPath = 'D:\web projects\DevPilot\docs\report\final\DevPilot_Final_Year_Project_Report.docx'
$reportPdfPath = 'D:\web projects\DevPilot\docs\report\final\DevPilot_Final_Year_Project_Report.pdf'
$reportWord = New-Object -ComObject Word.Application
$reportWord.Visible = $false
$reportWord.DisplayAlerts = 0
try {
    $reportDocument = $reportWord.Documents.Open($reportDocxPath, $false, $false)
    # Word materializes built-in index styles on first refresh. Set the actual
    # built-ins, not custom styles that Word renames when their names collide.
    for ($reportLevel = 0; $reportLevel -lt 3; $reportLevel++) {
        $reportStyle = $reportDocument.Styles.Item(-20 - $reportLevel)
        $reportStyle.Font.Name = 'Times New Roman'
        $reportStyle.Font.Size = 12
        $reportStyle.Font.Bold = [int]($reportLevel -eq 0)
        $reportStyle.ParagraphFormat.LineSpacingRule = 0
        $reportStyle.ParagraphFormat.SpaceBefore = 0
        $reportStyle.ParagraphFormat.SpaceAfter = 0
        $reportStyle.ParagraphFormat.LeftIndent = $reportLevel * 12.75
    }
    $reportStyle = $reportDocument.Styles.Item(-36)
    $reportStyle.Font.Name = 'Times New Roman'
    $reportStyle.Font.Size = 12
    $reportStyle.ParagraphFormat.LineSpacingRule = 0
    $reportStyle.ParagraphFormat.SpaceBefore = 0
    $reportStyle.ParagraphFormat.SpaceAfter = 6
    for ($reportPass = 0; $reportPass -lt 4; $reportPass++) {
        [void]$reportDocument.Fields.Update()
        $reportDocument.Repaginate()
        foreach ($reportIndex in $reportDocument.TablesOfContents) { $reportIndex.Update() }
        foreach ($reportIndex in $reportDocument.TablesOfFigures) { $reportIndex.Update() }
    }
    $reportDocument.Save()
    $reportDocument.ExportAsFixedFormat($reportPdfPath, 17)
    Write-Output ('Pages: ' + $reportDocument.ComputeStatistics(2))
    Write-Output ('Tables of contents: ' + $reportDocument.TablesOfContents.Count)
    Write-Output ('Lists of figures/tables: ' + $reportDocument.TablesOfFigures.Count)
    $reportDocument.Close(0)
} finally {
    if ($reportWord.Documents.Count -eq 0) { $reportWord.Quit() }
}
