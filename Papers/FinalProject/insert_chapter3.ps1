param(
    [string]$SourceDoc = "",
    [string]$OutputDoc = "Papers\FinalProject\thesis_with_chapter3.docx"
)

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.IO.Compression.FileSystem

function New-WTextRun([System.Xml.XmlDocument]$doc, [string]$text, [bool]$bold = $false) {
    $w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    $r = $doc.CreateElement("w", "r", $w)
    if ($bold) {
        $rPr = $doc.CreateElement("w", "rPr", $w)
        $b = $doc.CreateElement("w", "b", $w)
        [void]$rPr.AppendChild($b)
        [void]$r.AppendChild($rPr)
    }
    $t = $doc.CreateElement("w", "t", $w)
    $space = $doc.CreateAttribute("xml", "space", "http://www.w3.org/XML/1998/namespace")
    $space.Value = "preserve"
    [void]$t.Attributes.Append($space)
    $t.InnerText = $text
    [void]$r.AppendChild($t)
    return $r
}

function New-Paragraph([System.Xml.XmlDocument]$doc, [string]$style, [string]$text) {
    $w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    $p = $doc.CreateElement("w", "p", $w)
    if ($style) {
        $pPr = $doc.CreateElement("w", "pPr", $w)
        $pStyle = $doc.CreateElement("w", "pStyle", $w)
        $val = $doc.CreateAttribute("w", "val", $w)
        $val.Value = $style
        [void]$pStyle.Attributes.Append($val)
        [void]$pPr.AppendChild($pStyle)
        [void]$p.AppendChild($pPr)
    }
    [void]$p.AppendChild((New-WTextRun $doc $text))
    return $p
}

function New-TableCell([System.Xml.XmlDocument]$doc, [string]$text, [bool]$bold = $false) {
    $w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    $tc = $doc.CreateElement("w", "tc", $w)
    $tcPr = $doc.CreateElement("w", "tcPr", $w)
    $tcW = $doc.CreateElement("w", "tcW", $w)
    $type = $doc.CreateAttribute("w", "type", $w)
    $type.Value = "auto"
    [void]$tcW.Attributes.Append($type)
    [void]$tcPr.AppendChild($tcW)
    [void]$tc.AppendChild($tcPr)
    $p = $doc.CreateElement("w", "p", $w)
    [void]$p.AppendChild((New-WTextRun $doc $text $bold))
    [void]$tc.AppendChild($p)
    return $tc
}

function New-Table([System.Xml.XmlDocument]$doc, [object[]]$rows) {
    $w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    $tbl = $doc.CreateElement("w", "tbl", $w)

    $tblPr = $doc.CreateElement("w", "tblPr", $w)
    $tblStyle = $doc.CreateElement("w", "tblStyle", $w)
    $val = $doc.CreateAttribute("w", "val", $w)
    $val.Value = "TableGrid"
    [void]$tblStyle.Attributes.Append($val)
    [void]$tblPr.AppendChild($tblStyle)
    $tblW = $doc.CreateElement("w", "tblW", $w)
    $type = $doc.CreateAttribute("w", "type", $w)
    $type.Value = "auto"
    [void]$tblW.Attributes.Append($type)
    [void]$tblPr.AppendChild($tblW)
    [void]$tbl.AppendChild($tblPr)

    for ($i = 0; $i -lt $rows.Count; $i++) {
        $tr = $doc.CreateElement("w", "tr", $w)
        $isHeader = ($i -eq 0)
        foreach ($cellText in $rows[$i]) {
            [void]$tr.AppendChild((New-TableCell $doc $cellText $isHeader))
        }
        [void]$tbl.AppendChild($tr)
    }
    return $tbl
}

function New-UpdateFieldsSetting([System.Xml.XmlDocument]$doc) {
    $w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    $settings = $doc.DocumentElement
    $existing = $settings.GetElementsByTagName("updateFields", $w)
    if ($existing.Count -gt 0) { return }
    $node = $doc.CreateElement("w", "updateFields", $w)
    $val = $doc.CreateAttribute("w", "val", $w)
    $val.Value = "true"
    [void]$node.Attributes.Append($val)
    [void]$settings.AppendChild($node)
}

if ([string]::IsNullOrWhiteSpace($SourceDoc)) {
    $sourceCandidate = Get-ChildItem -LiteralPath "Papers\FinalProject" -Filter "*DoanNguyenNam.docx" |
        Where-Object { $_.Name -notmatch "with_chapter3" } |
        Select-Object -First 1
    if (-not $sourceCandidate) {
        throw "Could not find the source thesis docx matching *DoanNguyenNam.docx."
    }
    $sourcePath = $sourceCandidate.FullName
} else {
    $sourcePath = (Resolve-Path $SourceDoc).Path
}
$outputPath = Join-Path (Get-Location) $OutputDoc
Copy-Item -LiteralPath $sourcePath -Destination $outputPath -Force

$tmp = Join-Path $env:TEMP ("chapter3_docx_" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $tmp | Out-Null
[System.IO.Compression.ZipFile]::ExtractToDirectory($outputPath, $tmp)

$documentPath = Join-Path $tmp "word\document.xml"
[xml]$xml = Get-Content $documentPath -Raw -Encoding UTF8
$ns = New-Object System.Xml.XmlNamespaceManager($xml.NameTable)
$ns.AddNamespace("w", "http://schemas.openxmlformats.org/wordprocessingml/2006/main")

$body = $xml.SelectSingleNode("//w:body", $ns)
$insertBefore = $null
foreach ($p in $body.SelectNodes("./w:p", $ns)) {
    $styleNode = $p.SelectSingleNode("./w:pPr/w:pStyle", $ns)
    $text = (($p.SelectNodes(".//w:t", $ns) | ForEach-Object { $_."#text" }) -join "").Trim()
    if ($styleNode -and $styleNode.GetAttribute("val", "http://schemas.openxmlformats.org/wordprocessingml/2006/main") -eq "Heading1" -and $text -eq "CONCLUSION") {
        $insertBefore = $p
        break
    }
}
if (-not $insertBefore) {
    throw "Could not find the Heading1 paragraph 'CONCLUSION' to insert Chapter 3 before."
}

$chapterPath = Join-Path "Papers\FinalProject" "chapter_03_related_work.md"
$lines = Get-Content -LiteralPath $chapterPath -Encoding UTF8
$paragraph = New-Object System.Collections.Generic.List[string]

function Convert-InlineMarkdown([string]$text) {
    $result = $text.Trim()
    $result = $result -replace '\*\*', ''
    $result = $result -replace '\*', ''
    $result = $result -replace '`', ''
    return $result
}

function Flush-Paragraph() {
    if ($paragraph.Count -eq 0) { return }
    $text = Convert-InlineMarkdown (($paragraph -join ' ') -replace '\s+', ' ')
    if ($text.Length -gt 0) {
        [void]$body.InsertBefore((New-Paragraph $xml $null $text), $insertBefore)
    }
    $paragraph.Clear()
}

$i = 0
while ($i -lt $lines.Count) {
    $line = $lines[$i]
    $trim = $line.Trim()

    if ($trim.Length -eq 0) {
        Flush-Paragraph
        $i++
        continue
    }

    if ($trim -match '^\|(.+)\|$') {
        Flush-Paragraph
        $tableRows = @()
        while ($i -lt $lines.Count -and $lines[$i].Trim() -match '^\|(.+)\|$') {
            $tableLine = $lines[$i].Trim()
            if ($tableLine -notmatch '^\|[\s:\-]+\|') {
                $cells = $tableLine.Trim('|').Split('|') | ForEach-Object { Convert-InlineMarkdown $_ }
                $tableRows += ,$cells
            }
            $i++
        }
        if ($tableRows.Count -gt 0) {
            [void]$body.InsertBefore((New-Table $xml $tableRows), $insertBefore)
            [void]$body.InsertBefore((New-Paragraph $xml $null ""), $insertBefore)
        }
        continue
    }

    if ($trim -match '^(#{1,6})\s+(.+)$') {
        Flush-Paragraph
        $level = $matches[1].Length
        $heading = Convert-InlineMarkdown $matches[2]
        if ($level -eq 1) {
            $heading = "RELATED WORK"
            $style = "Heading1"
        } elseif ($level -eq 2) {
            $style = "Heading2"
        } else {
            $style = "Heading3"
        }
        [void]$body.InsertBefore((New-Paragraph $xml $style $heading), $insertBefore)
        $i++
        continue
    }

    if ($trim -match '^>\s?(.*)$') {
        $quote = $matches[1].Trim()
        if ($quote.Length -gt 0) {
            $paragraph.Add($quote)
        }
        $i++
        continue
    }

    $paragraph.Add($trim)
    $i++
}
Flush-Paragraph

foreach ($p in $body.SelectNodes("./w:p", $ns)) {
    $styleNode = $p.SelectSingleNode("./w:pPr/w:pStyle", $ns)
    $textNodes = $p.SelectNodes(".//w:t", $ns)
    $text = (($textNodes | ForEach-Object { $_."#text" }) -join "").Trim()
    if ($styleNode -and $styleNode.GetAttribute("val", "http://schemas.openxmlformats.org/wordprocessingml/2006/main") -eq "Heading1" -and $text -eq "REFRENCES" -and $textNodes.Count -gt 0) {
        $textNodes.Item(0).InnerText = "REFERENCES"
        for ($i = 1; $i -lt $textNodes.Count; $i++) {
            $textNodes.Item($i).InnerText = ""
        }
    }
}

$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$documentXml = $xml.OuterXml.Replace(">REFRENCES<", ">REFERENCES<")
[System.IO.File]::WriteAllText($documentPath, $documentXml, $utf8NoBom)

$settingsPath = Join-Path $tmp "word\settings.xml"
if (Test-Path $settingsPath) {
    [xml]$settingsXml = Get-Content $settingsPath -Raw -Encoding UTF8
    New-UpdateFieldsSetting $settingsXml
    [System.IO.File]::WriteAllText($settingsPath, $settingsXml.OuterXml, $utf8NoBom)
}

Remove-Item -LiteralPath $outputPath -Force
[System.IO.Compression.ZipFile]::CreateFromDirectory($tmp, $outputPath)
Remove-Item -LiteralPath $tmp -Recurse -Force

$linker = Join-Path "Papers\FinalProject" "link_docx_citations.py"
if (Test-Path $linker) {
    python $linker $outputPath
}

Write-Host "Created $outputPath"
