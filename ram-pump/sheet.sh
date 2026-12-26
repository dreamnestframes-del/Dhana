#!/bin/bash
# sheet.sh dir out.jpg cols : contact sheet of a folder of stills
n=$(ls $1/*.png | wc -l); ffmpeg -v error -y -pattern_type glob -i "$1/*.png" -vf "scale=360:-2,tile=$3x$(((n+$3-1)/$3))" -frames:v 1 $2
