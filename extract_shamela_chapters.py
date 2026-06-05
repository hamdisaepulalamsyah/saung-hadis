import subprocess
import os
import json

output_path = r"D:\saung-hadis\shamela_chapters.json"

# We build a PowerShell script that loops through the books, connects to each database,
# extracts titles and hadith indices, maps them in memory, and writes the JSON file directly.
ps_code = f"""
$dbs = @{{
    "bukhari" = @{{ path = "D:\\shamela_arrawdah\\Books\\Archive\\8.mdb"; bkid = "31685" }}
    "muslim" = @{{ path = "D:\\shamela_arrawdah\\Books\\Archive\\8.mdb"; bkid = "31689" }}
    "nasai" = @{{ path = "D:\\shamela_arrawdah\\Books\\Archive\\3.mdb"; bkid = "31601" }}
    "tirmidzi" = @{{ path = "D:\\shamela_arrawdah\\Books\\Archive\\7.mdb"; bkid = "31678" }}
}}

$result = @{{}}

foreach ($bookKey in $dbs.Keys) {{
    $db = $dbs[$bookKey]
    $path = $db.path
    $bkid = $db.bkid
    
    if (-not (Test-Path $path)) {{
        continue
    }}
    
    $conn = New-Object -ComObject ADODB.Connection
    $connStr = "Provider=Microsoft.Jet.OLEDB.4.0;Data Source=$path;"
    
    try {{
        $conn.Open($connStr)
        
        # 1. Fetch all titles ordered by id
        $rs_titles = New-Object -ComObject ADODB.Recordset
        $rs_titles.Open("SELECT tit, lvl, id FROM [t$bkid] ORDER BY id ASC", $conn)
        $titles = @()
        while (-not $rs_titles.EOF) {{
            $titVal = $rs_titles.Fields.Item("tit").Value
            $lvlVal = $rs_titles.Fields.Item("lvl").Value
            $idVal = $rs_titles.Fields.Item("id").Value
            if ($titVal -ne $null) {{
                $titles += [PSCustomObject]@{{"tit" = $titVal.ToString().Trim(); "lvl" = [int]$lvlVal; "id" = [int]$idVal}}
            }}
            $rs_titles.MoveNext()
        }}
        $rs_titles.Close()
        
        # 2. Fetch all hadith records ordered by id
        $rs_hadiths = New-Object -ComObject ADODB.Recordset
        $rs_hadiths.Open("SELECT Hno, id FROM [b$bkid] WHERE Hno IS NOT NULL AND Hno > 0 ORDER BY id ASC", $conn)
        $hadiths = @()
        while (-not $rs_hadiths.EOF) {{
            $hnoVal = $rs_hadiths.Fields.Item("Hno").Value
            $idVal = $rs_hadiths.Fields.Item("id").Value
            $hadiths += [PSCustomObject]@{{"hno" = [int]$hnoVal; "id" = [int]$idVal}}
            $rs_hadiths.MoveNext()
        }}
        $rs_hadiths.Close()
        
        $conn.Close()
        
        # 3. Match in memory
        $bookMap = @{{}}
        $currentKitab = "كتاب عام"
        $currentBab = "باب عام"
        $titleIdx = 0
        
        foreach ($h in $hadiths) {{
            while ($titleIdx -lt $titles.Count -and $titles[$titleIdx].id -le $h.id) {{
                $t = $titles[$titleIdx]
                if ($t.lvl -eq 1) {{
                    $currentKitab = $t.tit
                    $currentBab = "عام"
                }} elseif ($t.lvl -ge 2) {{
                    $currentBab = $t.tit
                }}
                $titleIdx++
            }}
            
            $keyStr = $h.hno.ToString()
            $bookMap[$keyStr] = @{{
                "kitab" = $currentKitab
                "bab" = $currentBab
            }}
        }}
        
        $result[$bookKey] = $bookMap
        
    }} catch {{
        # Silent fail
    }}
}}

# Convert result to JSON and write to file directly using UTF8 encoding
$resultJson = ConvertTo-Json -InputObject $result -Depth 10
[System.IO.File]::WriteAllText("{output_path}", $resultJson, [System.Text.Encoding]::UTF8)
Write-Host "Done."
"""

ps_path = r"C:\Windows\SysWOW64\WindowsPowerShell\v1.0\powershell.exe"
if not os.path.exists(ps_path):
    ps_path = "powershell.exe"

print("Spawning 32-bit PowerShell to extract Shamela chapters directly to JSON...")
# We do not capture output, avoiding decode error
res = subprocess.run([ps_path, "-Command", ps_code])

print("Checking output file...")
if os.path.exists(output_path):
    try:
        with open(output_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        print(f"Extraction successful! Extracted books: {list(data.keys())}")
        for bk, val in data.items():
            print(f" - {bk}: {len(val)} entries mapped")
    except Exception as e:
        print(f"Failed to load output JSON: {e}")
else:
    print("Output file was not created!")
