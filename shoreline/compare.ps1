$ErrorActionPreference='Stop'
Push-Location "$PSScriptRoot/../out/shoreline"
try {
    $names='CoastClose','CoastAir','LakeClose','LakeAir'
    foreach ($name in $names) {
        $info=ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=width,height,nb_read_frames,duration -of json "$name.mp4" | ConvertFrom-Json
        $s=$info.streams[0]
        if ($s.width -ne 1280 -or $s.height -ne 720 -or $s.nb_read_frames -ne 192 -or [double]$s.duration -ne 8) {throw $name}
        Write-Output "$name passed"
    }
    ffmpeg -y -loglevel error -i CoastClose.mp4 -i CoastAir.mp4 -i LakeClose.mp4 -i LakeAir.mp4 -filter_complex "[0][1]hstack[c];[2][3]hstack[l];[c][l]vstack,scale=1920:1080" -c:v libx264 -crf 16 -movflags faststart Strand.mp4
    if ($LASTEXITCODE) {throw 'Comparison failed'}
    ffmpeg -y -loglevel error -ss 2 -i Strand.mp4 -frames:v 1 -vf scale=1200:-1 -q:v 2 Strand.jpg
} finally {Pop-Location}
