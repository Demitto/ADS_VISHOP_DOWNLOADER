# ADS VISHOP Downloader

Download ADS VISHOP sea-ice concentration images and save an additional image with the GPV wind overlay composited on top.

This is a small helper script for the ADS VISHOP imagery available at:

https://ads.nipr.ac.jp/vishop/#/monitor

## Requirements

- Python 3.10 or later
- Pillow

Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

Download Arctic sea-ice concentration for a date and create a wind-overlay composite:

```bash
python ads_seaice_download.py 2026-06-28 --out-dir outputs
```

The date can be written as `YYYY-MM-DD`, `YYYY/MM/DD`, or `YYYYMMDD`.

By default, the script saves:

```text
ads_seaice_concentration_YYYYMMDD_D_NP.png
ads_seaice_concentration_YYYYMMDD_D_NP_with_wind.png
```

Options:

```bash
python ads_seaice_download.py 2026-06-28 \
  --out-dir outputs \
  --region NP \
  --orbit D
```

- `--region NP`: Arctic
- `--region SP`: Antarctic
- `--orbit D`: Descend
- `--orbit A`: Ascend
- `--keep-wind-overlay`: also keep the raw GPV wind overlay PNG

## Use From Another Script

```python
from pathlib import Path

from ads_seaice_download import download_ads_seaice_images, parse_date

paths = download_ads_seaice_images(
    parse_date("2026-06-28"),
    out_dir=Path("outputs"),
    region="NP",
    orbit="D",
)

print(paths["seaice"])
print(paths["composite"])
```

## Notes

The script builds URLs from the same static image path pattern used by the ADS VISHOP web app. The upstream file layout may change without notice.
