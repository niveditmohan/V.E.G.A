$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$port = 8765
$data = if ($env:VEGA_DATA) { $env:VEGA_DATA } else { Join-Path $dir 'data' }   # ALL per-user data lives here
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$l = New-Object System.Net.HttpListener
$l.Prefixes.Add("http://localhost:$port/")
try { $l.Start() } catch { Write-Host "Port $port is busy. Close any other Vega window and try again."; Read-Host "Press Enter"; exit }
Write-Host "Vega is running at http://localhost:$port  -  keep this window open while you use it."
Write-Host "Your data is stored only in: $data"
Start-Process "http://localhost:$port/"
$pool = [runspacefactory]::CreateRunspacePool(1, 12)
$pool.Open()
$handler = {
  param($c, $dir, $port, $data)
  $q = $c.Request; $r = $c.Response; $p = $q.Url.AbsolutePath
  # Other websites must not be able to drive this local server (CAD runs, file saves, state writes).
  $origin = $q.Headers['Origin']
  if ($origin -and $origin -ne "http://localhost:$port" -and $origin -ne "http://127.0.0.1:$port") { $r.StatusCode = 403; $r.Close(); return }
  $hostH = [string]$q.Headers['Host']   # DNS-rebinding guard
  if ($hostH -ne "localhost:$port" -and $hostH -ne "127.0.0.1:$port") { $r.StatusCode = 403; $r.Close(); return }
  if ([string]$q.Headers['Sec-Fetch-Site'] -eq 'cross-site') { $r.StatusCode = 403; $r.Close(); return }
  $r.Headers.Add('X-Content-Type-Options', 'nosniff')
  function Body-Json { $sr = New-Object System.IO.StreamReader($q.InputStream, [Text.Encoding]::UTF8); return ($sr.ReadToEnd() | ConvertFrom-Json) }
  function Safe-Name($t) { return ([string]$t) -replace '[^A-Za-z0-9._ -]', '_' }
  function Proj-Dir($id) { $pid2 = ([string]$id) -replace '[^A-Za-z0-9_-]', ''; if (-not $pid2) { throw 'bad project' }; return (Join-Path (Join-Path $data 'projects') $pid2) }
  function Inside($path, $root) { return ([IO.Path]::GetFullPath($path)).StartsWith(([IO.Path]::GetFullPath($root).TrimEnd('\') + '\'), [StringComparison]::OrdinalIgnoreCase) }
  function Get-Py { $venv = Join-Path $dir '.venv_cad\Scripts\python.exe'; if (Test-Path $venv) { return ,@($venv) }; foreach ($n in 'py','python','python3') { if (Get-Command $n -ErrorAction SilentlyContinue) { if ($n -eq 'py') { return ,@('py','-3') } else { return ,@($n) } } } return $null }
  function Run-Py($py, $list, $ms) {
    $o = [IO.Path]::GetTempFileName(); $e = [IO.Path]::GetTempFileName()
    $pre = @(); if ($py.Count -gt 1) { $pre = $py[1..($py.Count - 1)] }
    $line = (@($pre) + @($list) | ForEach-Object { '"' + $_ + '"' }) -join ' '
    $pr = Start-Process -FilePath $py[0] -ArgumentList $line -NoNewWindow -PassThru -RedirectStandardOutput $o -RedirectStandardError $e
    if (-not $pr.WaitForExit($ms)) { try { $pr.Kill() } catch {}; return @{ ok = $false; err = 'timed out' } }
    $pr.WaitForExit()
    $res = @{ ok = ($pr.ExitCode -eq 0); out = [string](Get-Content $o -Raw); err = [string](Get-Content $e -Raw) }
    Remove-Item $o, $e -ErrorAction SilentlyContinue
    return $res
  }
  try {
    if ($p -like '/osiris/*') {
      $u = 'https://osirisai.live/api/' + $p.Substring(8) + $q.Url.Query
      $w = Invoke-WebRequest -UseBasicParsing -Uri $u -TimeoutSec 90 -Headers @{ 'User-Agent' = 'Mozilla/5.0 (Vega)' }
      $b = $w.RawContentStream.ToArray()
      $r.ContentType = 'application/json; charset=utf-8'
    }
    elseif ($p -eq '/ddg') {
      $term = $q.QueryString['q']
      $ua = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
      $h = Invoke-WebRequest -UseBasicParsing -Uri ('https://duckduckgo.com/?q=' + [Uri]::EscapeDataString($term) + '&iax=images&ia=images') -Headers @{ 'User-Agent' = $ua } -TimeoutSec 30
      $m = [regex]::Match($h.Content, 'vqd=["'']?([\d-]+)')
      $w = Invoke-WebRequest -UseBasicParsing -Uri ('https://duckduckgo.com/i.js?l=us-en&o=json&q=' + [Uri]::EscapeDataString($term) + '&vqd=' + $m.Groups[1].Value + '&f=,,,,,&p=1') -Headers @{ 'User-Agent' = $ua; 'Referer' = 'https://duckduckgo.com/' } -TimeoutSec 30
      $b = $w.RawContentStream.ToArray()
      $r.ContentType = 'application/json; charset=utf-8'
    }
    elseif ($p -eq '/fetch') {
      $u = $q.QueryString['u']
      if ($u -notmatch '^https?://' -or $u -match '^https?://(localhost|127\.|10\.|192\.168\.|169\.254\.)') { throw 'blocked' }
      $w = Invoke-WebRequest -UseBasicParsing -Uri $u -TimeoutSec 20 -Headers @{ 'User-Agent' = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'; 'Accept-Language' = 'en' }
      $b = [Text.Encoding]::UTF8.GetBytes([string]$w.Content)
      $r.ContentType = 'text/html; charset=utf-8'
    }
    elseif ($p -eq '/cad/status') {
      $py = Get-Py; $ok = $false; $why = 'Python was not found'
      if ($py) { $t = Run-Py $py @('-c', 'import build123d') 90000; $ok = $t.ok; if (-not $ok) { $why = 'build123d is not installed (run setup_cad.bat)' } }
      $b = [Text.Encoding]::UTF8.GetBytes((@{ ok = $ok; detail = $why } | ConvertTo-Json -Compress))
      $r.ContentType = 'application/json; charset=utf-8'
    }
    elseif ($p -eq '/cad') {
      $sr = New-Object System.IO.StreamReader($q.InputStream, [Text.Encoding]::UTF8)
      $code = [string]((($sr.ReadToEnd()) | ConvertFrom-Json).code)
      $py = Get-Py
      if (-not $py) { throw 'Python was not found. Run setup_cad.bat first.' }
      $tmp = Join-Path $data 'tmp'; New-Item -ItemType Directory -Force -Path $tmp | Out-Null
      $id = [Guid]::NewGuid().ToString('N'); $src = Join-Path $tmp "$id.py"; $out = Join-Path $tmp "$id.stl"
      [IO.File]::WriteAllText($src, $code, (New-Object Text.UTF8Encoding($false)))
      $t = Run-Py $py @((Join-Path $dir 'cad_runner.py'), $src, $out) 120000
      Remove-Item $src -ErrorAction SilentlyContinue
      if ($t.ok -and (Test-Path $out)) { $b = [IO.File]::ReadAllBytes($out); Remove-Item $out -ErrorAction SilentlyContinue; $r.ContentType = 'application/octet-stream' }
      else { $msg = $t.err; if (-not $msg) { $msg = 'CAD engine failed' }; $b = [Text.Encoding]::UTF8.GetBytes($msg); $r.StatusCode = 422; $r.ContentType = 'text/plain; charset=utf-8' }
    }
    elseif ($p -eq '/cad/build') {
      $code = [string](Body-Json).code
      $py = Get-Py
      if (-not $py) { throw 'Python was not found. Run setup_cad.bat first.' }
      $tmp = Join-Path $data 'tmp'; New-Item -ItemType Directory -Force -Path $tmp | Out-Null
      $id = [Guid]::NewGuid().ToString('N'); $src = Join-Path $tmp "$id.py"; $od = Join-Path $tmp $id
      [IO.File]::WriteAllText($src, $code, (New-Object Text.UTF8Encoding($false)))
      $t = Run-Py $py @((Join-Path $dir 'cad_runner.py'), $src, $od) 120000
      Remove-Item $src -ErrorAction SilentlyContinue
      $mf = Join-Path $od 'meta.json'
      if ($t.ok -and (Test-Path $mf)) {
        $files = @{}
        foreach ($f in (Get-ChildItem $od -File)) { if ($f.Name -ne 'meta.json') { $files[$f.Name] = [Convert]::ToBase64String([IO.File]::ReadAllBytes($f.FullName)) } }
        $metaRaw = [IO.File]::ReadAllText($mf, [Text.Encoding]::UTF8)
        $b = [Text.Encoding]::UTF8.GetBytes('{"meta":' + $metaRaw + ',"files":' + ($files | ConvertTo-Json -Compress) + '}')
        $r.ContentType = 'application/json; charset=utf-8'
      }
      else { $msg = $t.err; if (-not $msg) { $msg = 'CAD engine failed' }; $b = [Text.Encoding]::UTF8.GetBytes($msg); $r.StatusCode = 422; $r.ContentType = 'text/plain; charset=utf-8' }
      Remove-Item $od -Recurse -Force -ErrorAction SilentlyContinue
    }
    elseif ($p -eq '/save' -and $q.HttpMethod -eq 'POST') {
      # Writes ONLY inside vega_projects/<project>/ ; names are sanitised and the final path is verified.
      $j = Body-Json; $pd = Proj-Dir $j.project; $name = Safe-Name $j.name
      if (-not $name -or $name.StartsWith('.')) { throw 'bad name' }
      if ($j.b64 -and ([string]$j.b64).Length -gt 60000000) { throw 'file too large' }
      New-Item -ItemType Directory -Force -Path $pd | Out-Null
      $target = Join-Path $pd $name
      if (-not (Inside $target $pd)) { throw 'blocked' }
      if ($j.b64) { [IO.File]::WriteAllBytes($target, [Convert]::FromBase64String([string]$j.b64)) }
      else { [IO.File]::WriteAllText($target, [string]$j.text, (New-Object Text.UTF8Encoding($false))) }
      $b = [Text.Encoding]::UTF8.GetBytes((@{ ok = $true; name = $name; path = "data/projects/" + (Split-Path $pd -Leaf) + "/" + $name } | ConvertTo-Json -Compress))
      $r.ContentType = 'application/json; charset=utf-8'
    }
    elseif ($p -eq '/files') {
      $pd = Proj-Dir $q.QueryString['project']; $list = @()
      if (Test-Path $pd) { $list = @(Get-ChildItem $pd -File | ForEach-Object { @{ name = $_.Name; size = $_.Length; time = $_.LastWriteTimeUtc.ToString('o') } }) }
      $b = [Text.Encoding]::UTF8.GetBytes((@{ files = @($list) } | ConvertTo-Json -Depth 4 -Compress))
      $r.ContentType = 'application/json; charset=utf-8'
    }
    elseif ($p -eq '/file') {
      $pd = Proj-Dir $q.QueryString['project']; $target = Join-Path $pd (Safe-Name $q.QueryString['name'])
      if (-not (Inside $target $pd) -or -not (Test-Path $target -PathType Leaf)) { throw 'not found' }
      $b = [IO.File]::ReadAllBytes($target); $r.ContentType = 'application/octet-stream'
    }
    elseif ($p -eq '/delete' -and $q.HttpMethod -eq 'POST') {
      # Destructive: the page asks the user to confirm before it ever calls this.
      $j = Body-Json; $pd = Proj-Dir $j.project; $target = Join-Path $pd (Safe-Name $j.name)
      if (-not (Inside $target $pd) -or -not (Test-Path $target -PathType Leaf)) { throw 'not found' }
      Remove-Item $target -Force
      $b = [Text.Encoding]::UTF8.GetBytes('{"ok":true}'); $r.ContentType = 'application/json; charset=utf-8'
    }
    elseif ($p -eq '/wipe' -and $q.HttpMethod -eq 'POST') {
      # Erases everything Vega stored for this user (the page asks for confirmation first).
      $j = Body-Json
      if ($j.confirm -ne 'ERASE') { throw 'not confirmed' }
      if ((Test-Path $data) -and (Split-Path $data -Leaf)) { Remove-Item $data -Recurse -Force -ErrorAction SilentlyContinue }
      $b = [Text.Encoding]::UTF8.GetBytes('{"ok":true}'); $r.ContentType = 'application/json; charset=utf-8'
    }
    elseif ($p -like '/docs/*') {
      $map = @{ privacy = 'docs\PRIVACY.md'; terms = 'docs\TERMS.md'; notices = 'docs\THIRD_PARTY_NOTICES.md'; license = 'LICENSE'; security = 'SECURITY.md' }
      $key = ($p.Substring(6).ToLower()) -replace '[^a-z]', ''
      if (-not $map.ContainsKey($key)) { throw 'not found' }
      $b = [IO.File]::ReadAllBytes((Join-Path $dir $map[$key])); $r.ContentType = 'text/plain; charset=utf-8'
    }
    elseif ($p -eq '/state') {
      $f = Join-Path $data 'vega_state.json'
      if ($q.HttpMethod -eq 'POST') {
        New-Item -ItemType Directory -Force -Path $data | Out-Null
        $sr = New-Object System.IO.StreamReader($q.InputStream, [Text.Encoding]::UTF8)
        [IO.File]::WriteAllText($f, $sr.ReadToEnd(), (New-Object Text.UTF8Encoding($false)))
        $b = [Text.Encoding]::UTF8.GetBytes('{}')
      }
      elseif (Test-Path $f) { $b = [IO.File]::ReadAllBytes($f) }
      else { $b = [Text.Encoding]::UTF8.GetBytes('{}') }
      $r.ContentType = 'application/json; charset=utf-8'
    }
    else {
      $b = [IO.File]::ReadAllBytes((Join-Path $dir 'VEGA.html'))
      $r.ContentType = 'text/html; charset=utf-8'
      $r.Headers.Add('Cache-Control', 'no-store')
    }
    $r.OutputStream.Write($b, 0, $b.Length)
  } catch { $r.StatusCode = 502 }
  $r.Close()
}
while ($l.IsListening) {
  $c = $l.GetContext()
  $ps = [powershell]::Create()
  $ps.RunspacePool = $pool
  [void]$ps.AddScript($handler).AddArgument($c).AddArgument($dir).AddArgument($port).AddArgument($data)
  [void]$ps.BeginInvoke()
}
