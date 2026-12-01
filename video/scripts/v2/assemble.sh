set -e
cd "$(dirname "$0")"
ENC="-c:v libx264 -preset medium -crf 17 -profile:v high -level 4.1 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv"
# 1) TEST v2 sequence: cup -> Abdurahman -> page turn -> pen tick (Motion carried) -> pen down
ffmpeg -v error -y -i i1_cup.mp4 -i abdu_v2.mp4 -i i3_turn.mp4 -i i4_tick.mp4 -i i5_down.mp4 -i mix.wav -filter_complex \
 "[0:v][1:v][2:v][3:v][4:v]concat=n=5:v=1:a=0,settb=1/30,format=yuv420p[v]" -map "[v]" -map 5:a $ENC -c:a aac -b:a 192k -ar 48000 -movflags +faststart -shortest TEST_v2.mp4
# 2) before/after: v1 (clip 0.6-15.2) vs v2 presenter segment, v2 audio
ffmpeg -v error -y -loop 1 -t 14.6 -i sbs_frame.png -ss 0.6 -t 14.6 -i ../abdu/test_pub.mp4 -i abdu_v2.mp4 -ss 4.0 -t 14.6 -i mix.wav -filter_complex \
 "[1:v]scale=912:513,setpts=PTS-STARTPTS[a];[2:v]scale=912:513[b];[0:v][a]overlay=32:303[t];[t][b]overlay=976:303,format=yuv420p[v]" -map "[v]" -map 3:a $ENC -c:a aac -b:a 192k -movflags +faststart -shortest TEST_v2_before_after.mp4
for f in TEST_v2.mp4 TEST_v2_before_after.mp4; do echo $f $(ffprobe -v error -show_entries format=duration -of csv=p=0 $f); done
