#!/bin/bash
# Rebuild a flat, rescan-friendly OrzMusic library from its CAS volume + DB metadata.
# Use when the original source library directory is empty and only CAS/DB remain.
#
#   MAP=/tmp/map.tsv CAS_DIR=/var/lib/docker/volumes/orzmusic_cas_data/_data \
#   OUT=/mnt/e/deploy/migration/music bash orzmusic_rebuild_library.sh
#
# Produce MAP first (inside the db container, then docker cp out):
#   psql -U vapor_username -d vapor_database -c "\copy (select s.sha256, s.file_format,
#     regexp_replace(s.title,'[\t\n\r]+',' ','g'), regexp_replace(coalesce(a.name,''),'[\t\n\r]+',' ','g')
#     from songs s left join artists a on a.id=s.artist_id order by s.title) to '/tmp/map.tsv' with (format text)"
# Do NOT use E'\t' here: nested quoting through `wsl -e docker exec -c` eats it (type "e" does not exist).
set -u
CAS=${CAS_DIR:-/var/lib/docker/volumes/orzmusic_cas_data/_data}
OUT=${OUT:-./music}
MAP=${MAP:-/tmp/map.tsv}

[ -f "$MAP" ] || { echo "missing map: $MAP"; exit 1; }
cols=$(awk -F'\t' '{print NF}' "$MAP" | sort -u | tr '\n' ',' )
[ "$cols" = "4," ] || { echo "unexpected column count(s): $cols (want 4)"; exit 1; }

mkdir -p "$OUT"
copied=0; missing=0
: > /tmp/build_lib.missing
while IFS=$'\t' read -r sha fmt title artist; do
  [ -z "${sha:-}" ] && continue
  src="$CAS/${sha:0:2}/$sha.$fmt"
  if [ ! -f "$src" ]; then
    echo "$sha $fmt" >> /tmp/build_lib.missing
    missing=$((missing+1)); continue
  fi
  if [ -n "$artist" ]; then base="$artist - $title"; else base="$title"; fi
  clean=$(printf '%s' "$base" | tr '/\\:*?"<>|' '_________' | tr -d '\000-\037' | cut -c1-160)
  clean=$(printf '%s' "$clean" | sed 's/[. ]*$//')
  [ -z "$clean" ] && clean="untitled"
  dest="$OUT/$clean.$fmt"
  n=1
  while [ -e "$dest" ]; do n=$((n+1)); dest="$OUT/$clean-$n.$fmt"; done
  cp "$src" "$dest"
  copied=$((copied+1))
done < "$MAP"

echo "copied=$copied missing=$missing"
echo "files=$(ls -1 "$OUT" | wc -l)"
du -sh "$OUT"
echo "by-format:"; ls -1 "$OUT" | sed 's/.*\.//' | sort | uniq -c | sort -rn
[ "$missing" -eq 0 ] || echo "WARN: missing objects listed in /tmp/build_lib.missing"
