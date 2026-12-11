# AntTerrClim file naming for the AADC bucket

Notes on the files uploaded so far to
`s3://aadc-eds/45d3d5d3-c732-412f-a05b-683d35489515/` (3,587 GeoTIFFs as of
2026-12-09), ahead of indexing them as a single data cube (GDAL multidim VRT,
STAC, Icechunk).

## Requested pattern

```
AntTerrClim_<variable>_<domain>_<gcm>_<rcm>_<period>_<MM>.tif
```

```
AntTerrClim_temp_continent_CESM2_HCLIM_1995-2014_01.tif
AntTerrClim_temp_icefree_MPI-ESM1-2-LR_RACMO_2081-2100_12.tif
AntTerrClim_seaiceconc15_icefree_ERA5_MetUM_1995-2014_11.tif
```

Rules:

1. **Month is a two-digit number, `01` to `12`, in the last field.** No month
   names.
2. **Every file name has the same seven fields**, in the same order.
3. **Underscore separates fields; hyphens only inside a field**
   (`MPI-ESM1-2-LR`, `1995-2014`). The current names already do this.
4. **The file name carries everything.** Directories can repeat the fields
   (the current `variable/period/gcm/rcm/domain/` layout is fine) but must
   not hold anything the file name lacks.
5. **Put the files under a version folder**, e.g. `.../v1/temp/...`. If a
   file is ever corrected, it goes in `v2/` under a new key and is not
   overwritten in place: the index stores byte positions inside each file,
   and a replaced file silently breaks them.

## Why the current names need to change

- **Month names** (`January`, `February`, ...) sort alphabetically as April,
  August, December, ..., and need an English lookup table to turn back into
  a month. The indexing tools read digits from file names.
- **The sea ice files have no domain field.** The 371 `seaiceconc`,
  `seaiceconc15` and `seaiceconc25` files have six fields where all others
  have seven; their domain (`continent` or `icefree`) is only in the folder
  name.
- **The month is in the middle** of the name (between RCM and domain). With
  it last, the twelve files of a series sit together and in calendar order.

## Please also record (README or metadata, not the file name)

- The scenario for each period: 1995-2014 historical (evaluation for ERA5),
  2041-2060 and 2081-2100 ssp370.
- What the variable suffixes mean: `seaiceconc15` / `seaiceconc25` (buffer
  radius in km), `degday0` / `degdayminus5` (threshold in °C), `mean` vs
  `tot`.
- Units for each variable. The files have none set, and the band is
  labelled `mean` or `ice_free_domain` rather than the variable.

## If the files are being rewritten anyway

All files share one grid (667 x 667 cells, 10 km, EPSG:3031, Float32, NaN
nodata), which is ideal. Two changes to the GeoTIFF options would make them
much better for cloud indexing:

- one block per file rather than 3-row strips (currently 223 pieces per
  file), e.g. in terra: `gdal = c("COMPRESS=DEFLATE", "BLOCKYSIZE=667")`
- DEFLATE (or ZSTD) compression with no predictor, in place of LZW

## Upload status

The upload looked to be still in progress on 2026-12-09: `seaiceconc25` has
only the 1995-2014 period, and its ERA5/MetUM set is missing September. It
is easiest to switch naming before the remainder goes up, then replace what
is already there.
