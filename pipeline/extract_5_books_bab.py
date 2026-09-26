import os, sys, json, subprocess
sys.stdout.reconfigure(encoding='utf-8')

ps1_script = r"""
$archiveDir = "D:\Software\shamela\Books\Archive"
$outputFile = "scratch\extracted_5_bab.json"

function MapBook($file, $bkid, $hCol, $bookKey) {
    Write-Host "Extracting $bookKey from $file (b$bkid / t$bkid)..."
    $conn = New-Object -ComObject ADODB.Connection
    $conn.Open("Provider=Microsoft.Jet.OLEDB.4.0;Data Source=$archiveDir\$file;")
    
    # Ambil semua t
    $rsT = $conn.Execute("SELECT id, lvl, tit FROM [t$bkid] ORDER BY id")
    $titles = @{}
    while (-not $rsT.EOF) {
        $tid = [int]$rsT.Fields.Item('id').Value
        $titles[$tid] = @{
            lvl = [int]$rsT.Fields.Item('lvl').Value
            tit = [string]$rsT.Fields.Item('tit').Value
        }
        $rsT.MoveNext()
    }
    $rsT.Close()
    
    # Ambil max ID
    $maxId = $conn.Execute("SELECT MAX(id) FROM [b$bkid]").Fields.Item(0).Value
    
    # Ambil b records
    $rsB = $conn.Execute("SELECT id, $hCol FROM [b$bkid] WHERE $hCol > 0 ORDER BY id")
    $bRecords = @{}
    while (-not $rsB.EOF) {
        $bid = [int]$rsB.Fields.Item('id').Value
        $hno = [int]$rsB.Fields.Item($hCol).Value
        $bRecords[$bid] = $hno
        $rsB.MoveNext()
    }
    $rsB.Close()
    $conn.Close()
    
    $currentKitab = ""
    $currentBab = ""
    $mapped = @{}
    
    for ($i = 1; $i -le $maxId; $i++) {
        if ($titles.ContainsKey($i)) {
            $t = $titles[$i]
            # Deteksi apakah judul adalah nama Kitab (kitab_bab) atau Bab
            $isKitabTitle = ($t.lvl -eq 1) -or 
                            ($t.tit -match "^\d+\s*-\s*كتاب") -or 
                            ($t.tit -match "^كتاب\s+") -or 
                            ($t.tit -match "^أبواب\s+") -or
                            ($t.tit -match "^المقدمة") -or
                            ($t.tit -match "^مسند\s+") -or
                            ($t.tit -match "^تتمة\s+مسند") -or
                            ($t.tit -match "^الملحق\s+")
            
            if ($isKitabTitle) {
                $currentKitab = $t.tit.Trim()
                $currentBab = ""
            } elseif ($t.lvl -ge 2) {
                $currentBab = $t.tit.Trim()
            }
        }
        if ($bRecords.ContainsKey($i)) {
            $hno = $bRecords[$i]
            $kName = if ($currentKitab) { $currentKitab } else { "أبواب عامة" }
            $bName = if ($currentBab) { $currentBab } else { "باب" }
            
            # Simpan dengan kunci string nomor hadis
            $mapped[[string]$hno] = @{
                kitab_bab = $kName
                bab = $bName
            }
        }
    }
    
    Write-Host "  -> $bookKey : $($mapped.Count) hadis berhasil dipetakan."
    return $mapped
}

$all = @{}
$all["abi_dawud"] = MapBook "8.mdb" "31688" "Hno" "abi_dawud"
$all["ibn_majah"] = MapBook "5.mdb" "1198" "hno" "ibn_majah"
$all["malik"] = MapBook "8.mdb" "31686" "bhno" "malik"
$all["darimi"] = MapBook "8.mdb" "31723" "Hno" "darimi"
$all["ahmad"] = MapBook "5.mdb" "13157" "hno" "ahmad"

Write-Host "Menyimpan ke $outputFile ..."
$json = $all | ConvertTo-Json -Depth 4
[System.IO.File]::WriteAllText($outputFile, $json, [System.Text.Encoding]::UTF8)
Write-Host "Selesai!"
"""

ps1_path = "scratch/extract_5_books.ps1"
with open(ps1_path, "w", encoding="utf-8-sig") as f:
    f.write(ps1_script)

print("Menjalankan ekstraksi 5 kitab via 32-bit PowerShell...")
res = subprocess.run([
    r"C:\Windows\SysWOW64\WindowsPowerShell\v1.0\powershell.exe",
    "-ExecutionPolicy", "Bypass",
    "-File", ps1_path
], capture_output=True, text=True, encoding="cp1256", errors="replace")

print(res.stdout)
if res.stderr:
    print("STDERR:", res.stderr)
