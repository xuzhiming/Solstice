#!/bin/bash
set -eu
cd "$(dirname "$0")/../out"
paper='#191418'
ink='#f2dfc6'
title() {
    magick -size "${1}x64" "xc:$paper" -font Hiragino-Sans-GB-W6 -pointsize 26 \
        -fill "$ink" -gravity West -annotate +20+0 "$2" "$3"
}

case "${1:-vi}" in
    vi)
        before=V; after=VI; folder=proofs
        previous=第五版; current=第六版; changes=树干、藤叶与溪岸
        ;;
    vii)
        before=VI; after=VII; folder=vii/proofs
        previous=第六版; current=第七版; changes=林间雾光、溪流与树皮纤维
        ;;
    *) exit 2 ;;
esac

title 1512 '原图   /   构图与光色参考' "$folder/reference-label.png"
title 1512 "$previous   /   本机基线" "$folder/$before-label.png"
title 1512 "$current   /   $changes" "$folder/$after-label.png"
magick "$folder/reference-label.png" \( ../assets/IMG_1366.jpeg -resize 1512x648! \) \
    "$folder/$before-label.png" "$folder/${before}_Glade.png" "$folder/$after-label.png" "$folder/${after}_Glade.png" \
    -background "$paper" -append -bordercolor "$paper" -border 18 -quality 96 "Solstice_${after}_compare.jpg"

pair() {
    local left="$folder/${before}_$1" right="$folder/${after}_$1"
    title 1200 "$previous   /   $2" "$left-label.png"
    title 1200 "$current   /   $2" "$right-label.png"
    magick \( "$left-label.png" "$left.png" -append \) \
        \( "$right-label.png" "$right.png" -append \) \
        -bordercolor "$paper" -border 6x0 +append "$folder/pair_$1.png"
}

pair Burl '树瘤与攀藤'
pair Scar '纵裂与翘皮'
if [ "$after" = VII ]; then
    for version in VI VII; do
        magick "Solstice_${version}_full.png" -crop 1200x432+970+1008 +repage "$folder/${version}_Stream.png"
        magick "Solstice_${version}_full.png" -crop 1200x780+1080+374 +repage "$folder/${version}_Haze.png"
    done
    pair Stream '浅滩与溪面反射'
    pair Haze '林间雾光与远岸'
    magick "$folder/pair_Haze.png" "$folder/pair_Stream.png" \
        -background "$paper" -append -bordercolor "$paper" -border 14 -quality 96 Solstice_VII_water.jpg
    magick Solstice_VII_full.png -resize 1862x -quality 95 Solstice_VII_preview.jpg
    pairs=("$folder/pair_Burl.png" "$folder/pair_Scar.png")
else
    pair Bank '右岸朽木与蕨丛'
    pairs=("$folder/pair_Burl.png" "$folder/pair_Scar.png" "$folder/pair_Bank.png")
fi
magick "${pairs[@]}" -background "$paper" -append -bordercolor "$paper" -border 14 -quality 96 "Solstice_${after}_detail.jpg"
