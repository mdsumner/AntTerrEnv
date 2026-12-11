#!/bin/bash --login
#SBATCH --job-name=antterrclim-cog
#SBATCH --account=pawsey1362
#SBATCH --partition=work
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --time=01:00:00
#SBATCH --output=antterrclim-cog-%j.out
# AntTerrClim GeoTIFFs: AADC bucket -> Setonix scratch -> COGs -> Acacia.
# About 3,800 files of 667 x 667 cells, under 1 GB; minutes of work.
#
#   sbatch pawsey/antterrclim_cog.slurm
#
#   SRC_REMOTE  rclone path of the uploaded v1 files (default
#               cpatterson:aadc-eds/45d3d5d3-c732-412f-a05b-683d35489515/v1;
#               cpatterson is an S3 remote for the AADC transfer endpoint)
#   DST_REMOTE  rclone path on Acacia (default
#               pawsey1197:aad-derived/antterrclim). Written below it:
#                 original/v1/  the files as uploaded, byte for byte
#                 cog/v1/       the COGs, same relative paths and names
#               A later layout goes in a new prefix beside cog/v1/ and never
#               over it: byte references are bound to the object scanned.
#   WORK        default $MYSCRATCH/antterrclim (scratch is purged; the copy
#               that is kept is original/v1/ on Acacia)
#   SIF         container with GDAL (default the gdal-r-python-extras SIF)
#
# Every step skips what is already done, so the job is resubmitted as is
# when more files are uploaded at the source. rclone runs on the host with
# its own configuration (no keys in the job or the environment).
set -uo pipefail
cd "${SLURM_SUBMIT_DIR:-$PWD}"
SRC_REMOTE=${SRC_REMOTE:-cpatterson:aadc-eds/45d3d5d3-c732-412f-a05b-683d35489515/v1}
DST_REMOTE=${DST_REMOTE:-pawsey1197:aad-derived/antterrclim}
command -v singularity > /dev/null || module load "${SINGULARITY_MODULE:-singularity/4.3.5-slurm}"
command -v rclone > /dev/null || module load "${RCLONE_MODULE:-rclone/1.68.1}"
command -v rclone > /dev/null || { echo "antterrclim-cog: no rclone (set RCLONE_MODULE)" >&2; exit 1; }
rclone lsf "$SRC_REMOTE" --max-depth 1 > /dev/null || { echo "antterrclim-cog: cannot list $SRC_REMOTE (is the rclone remote set up?)" >&2; exit 1; }
WORK=${WORK:-$MYSCRATCH/antterrclim}
SIF=${SIF:-$MYSOFTWARE/sif_lib/gdal-r-python-extras_2026-10-25.sif}
mkdir -p "$WORK/original/v1" "$WORK/cog/v1"
rc=0
rclone copy "$SRC_REMOTE" "$WORK/original/v1" --include '*.tif' --transfers 16 --checkers 16 || rc=1
rclone copy "$WORK/original/v1" "$DST_REMOTE/original/v1" --transfers 16 --checkers 16 || rc=1
WORKERS=${SLURM_CPUS_PER_TASK:-8} singularity exec "$SIF" bash "$PWD/pawsey/antterrclim_cog.sh" "$WORK/original/v1" "$WORK/cog/v1" || rc=1
rclone copy "$WORK/cog/v1" "$DST_REMOTE/cog/v1" --include '*.tif' --exclude '*.part.tif' --transfers 16 --checkers 16 || rc=1
rclone check "$WORK/cog/v1" "$DST_REMOTE/cog/v1" --one-way --size-only --include '*.tif' --exclude '*.part.tif' || rc=1
echo "antterrclim-cog: exit $rc"
exit $rc
