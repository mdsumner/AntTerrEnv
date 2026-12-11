#!/bin/bash
# antterrclim_cog.sh SRC OUT -- rewrite the AntTerrClim GeoTIFFs under SRC as
# Cloud Optimized GeoTIFFs under OUT, same relative paths and file names.
#
# Layout (as the other AAD COG collections): ZSTD level 17, no predictor,
# 512 x 512 tiles, no sparse tiles, AVERAGE overviews, statistics recomputed.
# Pixel values are unchanged: the band checksum of each output is compared
# with its source, and a file that differs is removed and reported.
# Files already in OUT are skipped, so a stopped run is rerun as is.
#
#   WORKERS  files at once (default 8)
#   GDAL_TRANSLATE, GDALINFO  the GDAL programs (default from PATH)
set -uo pipefail
SRC=${1:?source directory}; OUT=${2:?output directory}
export SRC OUT GT=${GDAL_TRANSLATE:-gdal_translate} GI=${GDALINFO:-gdalinfo}
one() {
  rel=$1; src=$SRC/$rel; dst=$OUT/$rel
  [ -s "$dst" ] && return 0
  mkdir -p "$(dirname "$dst")"
  "$GT" -q -of COG -co COMPRESS=ZSTD -co LEVEL=17 -co PREDICTOR=NO -co BLOCKSIZE=512 \
    -co SPARSE_OK=FALSE -co OVERVIEW_RESAMPLING=AVERAGE -co STATISTICS=YES \
    "$src" "$dst.part.tif" || { echo "FAILED $rel"; rm -f "$dst.part.tif"; return 1; }
  a=$("$GI" -checksum "$src" | grep -m1 Checksum=); b=$("$GI" -checksum "$dst.part.tif" | grep -m1 Checksum=)
  if [ -n "$a" ] && [ "$a" = "$b" ]; then mv "$dst.part.tif" "$dst"; rm -f "$dst.part.tif.aux.xml"
  else echo "DIFFERENT $rel ($a / $b)"; rm -f "$dst.part.tif" "$dst.part.tif.aux.xml"; return 1; fi
}
export -f one
mkdir -p "$OUT"
(cd "$SRC" && find . -name 'AntTerrClim_*.tif' | sed 's#^\./##' | sort) > "$OUT.list"
xargs -a "$OUT.list" -P "${WORKERS:-8}" -I{} bash -c 'one "$1"' _ {} | tee "$OUT.problems"
n=$(wc -l < "$OUT.list"); done_n=$(find "$OUT" -name 'AntTerrClim_*.tif' ! -name '*.part.tif' | wc -l)
echo "antterrclim_cog: $done_n of $n written, $(wc -l < "$OUT.problems") problems (see $OUT.problems)"
[ "$done_n" = "$n" ]
