#!/bin/bash
set -e
FF=$(.venv/bin/python -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())")
"$FF" -y -i build/cat.mp4 -r 30 \
 -vf "colorbalance=rm=-0.10:gm=-0.10:bm=0.05:rh=-0.08:gh=-0.08:bh=0.04:rs=-0.04:gs=-0.04:bs=0.02:pl=1,curves=master='0.0 0.04 0.5 0.58 1.0 0.94',eq=contrast=1.08,scale=1080:1920:flags=fast_bilinear,vignette=angle=0.62:x0=(w/2):y0=(h/2):aspect=0.75,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='Chitali Daniels':fontsize=46:fontcolor=white:shadowcolor=black:shadowx=2:shadowy=2:x=(w-text_w)/2:y=h*0.70:enable='between(t\,0\,5.5)',drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='Sales & Marketing Professional | Nairobi, Kenya':fontsize=26:fontcolor=white:shadowcolor=black:shadowx=2:shadowy=2:x=(w-text_w)/2:y=h*0.762:enable='between(t\,0\,5.5)',format=yuv420p" \
 -af "highpass=f=80,lowshelf=f=250:width=2:gain=-3.5dB,equalizer=f=3500:t=h:width=800:gain=4dB,afftdn=nr=10:nf=-40,acompressor=threshold=0.06:ratio=2.2:attack=4:release=250:knee=2.5:makeup=2.2,loudnorm=I=-16:TP=-1.0:LRA=11" \
 -c:v libx264 -preset veryfast -crf 19 -movflags +faststart \
 -c:a aac -b:a 192k -ac 2 -ar 48000 \
 output/Chitali_Daniels_Job_Introduction_1080x1920.mp4
