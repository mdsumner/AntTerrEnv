# AntTerrClim: hosting, the site, and user code

For Charlotte, 2026-12-14. Follows `AntTerrClim_file_naming.md`. It answers
the four questions from last week and lists what to do next, in an order you
can run yourself or hand back to us.

## Where things are now

| What | Where | Public |
|---|---|---|
| Your upload (7,074 GeoTIFFs) | AADC upload area, `aadc-eds/45d3d5d3-c732-412f-a05b-683d35489515/v1/` | no (embargoed) |
| The same files, unchanged | Acacia, `aad-derived/antterrclim/original/v1/` | yes |
| The same files as COGs | Acacia, `aad-derived/antterrclim/cog/v1/` | yes |
| Catalogue and viewer | https://mdsumner.github.io/AntTerrEnv/ | yes |
| Code for all of it | `mdsumner/AntTerrEnv`, branch `antterrclim-cog-catalogue` (`site/`, `pawsey/`) | yes |

The public address of the COGs is
`https://projects.pawsey.org.au/aad-derived/antterrclim/cog/v1/`. The long
identifier in the AADC path is the AADC's id for the dataset record (named
"AntTerrClim" there), not something we chose.

## Your four questions

### 1. Could the site be hosted on the project GitHub?

Yes, and that is the better home for it. The site is a handful of static files in one
folder (`site/`), built by one Python script from a list of file names. To
move it to `patch105/AntTerrClim`:

1. Copy `site/` into the repository (we can send this as a pull request).
2. In the repository settings, under Pages, choose "Deploy from a branch",
   branch `main`, folder `/docs`. Pages only offers `/` or `/docs`, so the
   folder is named `docs/` there.
3. The site appears at `https://patch105.github.io/AntTerrClim/`. Ours is
   then taken down or redirected.

Nothing in the pages depends on which account hosts them.

### 2. Would it link to the AADC bucket in the long run?

Yes, once the AADC record is public. No key is needed for reading single
files: the AADC has a download address for every file of a public dataset,

```
https://data.aad.gov.au/eds/api/dataset/<dataset id>/object/download?prefix=<path in the dataset>
```

which answers anyone, without a login, by redirecting to a signed address
that it generates on the spot (valid 24 hours). It also allows requests from
web pages on other sites, so the in-browser viewer can use it. The Antarctic
ecosystems explorer (https://mdsumner.github.io/Antarctica) reads the
Antarctic Ecosystem Inventory this way. The two-week key sent by email is
for the other kind of access: listing the bucket and bulk copying with S3
tools.

For AntTerrClim this does not work yet (checked 2026-12-14). The record
exists (dataset id `45d3d5d3-c732-412f-a05b-683d35489515`, approved) but its
visibility is "embargoed", and the download address returns an error. When
the embargo is lifted it should work the same way as the inventory, and the
site can then point at the AADC. That is a small change to how the site
builds addresses, not just a new base address.

Two things to confirm with the AADC at that point:

- that the published files keep the upload's folder layout, so the path
  after `prefix=` is the one we know;
- whether there is a public way to list the files. If not, the site's
  `manifest.tsv` is the list, and a whole-folder download (the first example
  under 4) stays an Acacia feature or needs the emailed key.

Acacia is project storage on Pawsey, not an archive. It is fine as the
working public copy, and is what the site uses until the embargo is lifted;
the AADC is the copy with a long-term commitment.

### 3. Should the files be re-uploaded to the AADC as COGs?

Yes, if the AADC copy will be the one people read from. Recommended: copy
the COGs from Acacia to the AADC exactly as they are, so both places hold
identical files and an address can be switched from one to the other.

What the COG rewrite changed, and what it did not:

- Pixel values are identical; every file was checked against its original.
- The originals store each file as 223 three-row strips. The COGs use four
  tiles plus a reduced-resolution overview and stored statistics, which is
  what cloud indexing and quick display want.
- The COGs are about 13 % larger in total (1.75 GB against 1.55 GB).
- They use ZSTD compression. Current GDAL, terra and rasterio read it; very
  old installations may not.

Timing matters. While the AADC record is embargoed, nothing refers to the
AADC files, so replacing them is harmless. So: confirm units first (below),
then upload once.

The `v1/` folder can be dropped in that final upload, so the published paths
start at the variable (`temp/1995-2014/...`). The folder was there so that a
corrected file would get a new address instead of replacing an old one. In
the published form the AADC dataset id can do that job, provided a corrected
release becomes a new AADC record with its own id and DOI, and files are not
replaced inside a published record. That is worth confirming with the AADC.
If files can change in place, keep `v1/`.

### 4. Can users be shown how to pick out the files they want?

Yes. The file names and folders are regular, so a selection is either a
folder or a filter on the name. Three ways, the first two tested against the
public files on 2026-12-14:

**Download a folder.** Folders run variable, period, driving model, regional
model, domain. All historical temperature (168 files):

```
aws s3 sync --no-sign-request --endpoint-url https://projects.pawsey.org.au \
  s3://aad-derived/antterrclim/cog/v1/temp/1995-2014/ temp_1995-2014/
```

Add `--exclude '*' --include '*_icefree_*'` for the ice-free domain only
(84 files).

**Filter the file list.** The site publishes the full list as
`manifest.tsv`. In Python:

```python
import csv, io, urllib.request
site = "https://mdsumner.github.io/AntTerrEnv/"
base = "https://projects.pawsey.org.au/aad-derived/antterrclim/cog/"
rows = csv.DictReader(io.TextIOWrapper(urllib.request.urlopen(site + "manifest.tsv"), "utf-8"), delimiter="\t")
urls = [base + r["key"] for r in rows if "/temp/1995-2014/" in r["key"] and "_continent_" in r["key"]]
```

**Read without downloading, in R.** Not yet run by us (no R on the build
machine), so treat as a draft:

```r
library(terra)
base <- "https://projects.pawsey.org.au/aad-derived/antterrclim/cog/"
m <- read.delim("https://mdsumner.github.io/AntTerrEnv/manifest.tsv")
keys <- grep("/temp/1995-2014/ERA5/RACMO/continent/", m$key, value = TRUE)
temp <- rast(paste0("/vsicurl/", base, sort(keys)))   # 12 layers, Jan to Dec
names(temp) <- month.abb
plot(temp[[1]])
```

These belong on the site as a "Get the data" page and in the project README.
A further step, once names and units are final, is a single index of the
whole collection (one object with variable, model, period and month as
dimensions), so users open one address instead of building file lists.

## What to do next, in order

1. **Confirm the variable table.** The descriptions and units on the site are
   our reading of the processing scripts and are marked unconfirmed. Blank:
   the bioclim variables, `seaiceedge`, `seaicedist`. Send corrections as a
   table of variable, description, units.
2. **Settle the ERA5/HCLIM gaps.** It has no files for the nine sea ice
   variables or for `solarnetmean` and `solarnettot`. Either upload them or
   tell us they do not exist, and the site will say so.
3. **Ask the AADC** whether replacing the upload with the COGs before the
   embargo is lifted is acceptable to them, how a later correction would be
   released (under 3), and the two points under 2.
4. **Upload the COGs to the AADC**, once 1 to 3 are settled. The upload
   credentials we used expire on 2026-12-22; later uploads need new ones.
5. **Move the site** to `patch105/AntTerrClim` and add the "Get the data"
   page.

## Running the copy again

When files are added or replaced at the AADC, the whole chain is one job on
Pawsey (Michael's account, a matter of minutes):

```
sbatch pawsey/antterrclim_cog.slurm
```

It copies new files from the AADC, keeps the originals on Acacia, writes and
checks the COGs, and uploads them. Files already done are skipped. Note that
a file replaced under the same name at the AADC is not picked up as new by
the COG step; tell us which files changed. Then the site is rebuilt from a
fresh file list (`python3 site/build.py`) and republished.
