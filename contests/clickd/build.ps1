$ErrorActionPreference = 'Stop'
# ClickD 三条竖版视频：渲染 + 编码
# 用法：pwsh build.ps1   （或右键"使用 PowerShell 运行"）
Copy-Item -Force ..\..\data\r231_video2.py .\make_videos.py -ErrorAction SilentlyContinue
python .\make_videos.py
$apps = @('clickd', 'clickd_go', 'clickd_connect')
foreach ($a in $apps) {
    & 'C:\ffmpeg\bin\ffmpeg.exe' -y -loglevel error -framerate 30 -i "frames_$a\%04d.png" `
        -c:v libx264 -pix_fmt yuv420p -crf 18 -movflags +faststart "${a}_download.mp4"
    Write-Host "encoded ${a}_download.mp4"
}
