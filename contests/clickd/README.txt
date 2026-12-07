ClickD · App Download Videos (3 deliverables)
============================================

Files
-----
clickd_download.mp4             1080x1920, 30 fps, 18 s, H.264 (ClickD)
clickd_go_download.mp4          1080x1920, 30 fps, 18 s, H.264 (ClickD Go)
clickd_connect_download.mp4     1080x1920, 30 fps, 18 s, H.264 (ClickD Connect)
editable_project_files.zip      Full generator: Python + config, re-render any text/colour

How it was built
----------------
The three videos are the same motion template driven by a JSON config, so any
copy change or brand colour change is a one-line edit and a re-render -- no
re-animating by hand.

  make_videos.py    frame renderer (Pillow), 1080x1920 @ 30 fps
  config.json       per-app name, tagline, three copy beats, brand colours
  build.ps1         renders frames and encodes with ffmpeg -> mp4

Re-render
---------
  python make_videos.py          # writes frames_<slug>/*.png
  ffmpeg -framerate 30 -i frames_<slug>/%04d.png -c:v libx264 -pix_fmt yuv420p \
         -crf 18 -movflags +faststart out.mp4

Timeline (identical in all three, 18 s)
---------------------------------------
0.2 s   app icon tile scales/fades in
0.9 s   app name, then tagline
2.3 s   beat 1  -- the problem / the promise
6.0 s   beat 2  -- what the app does
10.4 s  beat 3  -- the exact store instruction from the brief, word for word
10.4 s  App Store / Google Play badges fade in
15.7 s  end card: Download <app> free today

Copy is used verbatim as supplied in the brief. No music is embedded, so the
files drop straight into Reels / Feed placements and can be scored or captioned
per platform.
