#!/usr/bin/env python3
"""Download ADS VISHOP sea-ice concentration imagery and wind composites.

Examples:
    python ads_seaice_download.py 2026-06-28
    python ads_seaice_download.py 20260628 --out-dir outputs --orbit D --region NP

The script saves two files by default:
    ads_seaice_concentration_YYYYMMDD_D_NP.png
    ads_seaice_concentration_YYYYMMDD_D_NP_with_wind.png
"""

from __future__ import annotations

import argparse
import datetime as dt
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

try:
    from PIL import Image
except ImportError as exc:  # pragma: no cover - depends on caller environment
    raise SystemExit(
        "Pillow is required for image compositing. Install it with: pip install Pillow"
    ) from exc


DEFAULT_BASE_URL = "https://ads.nipr.ac.jp/vishop"
USER_AGENT = "ads-seaice-download/1.0"


def parse_date(value: str) -> dt.date:
    """Parse YYYY-MM-DD, YYYY/MM/DD, or YYYYMMDD into a date."""
    value = value.strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y%m%d"):
        try:
            return dt.datetime.strptime(value, fmt).date()
        except ValueError:
            pass
    raise argparse.ArgumentTypeError(
        f"invalid date: {value!r}; expected YYYY-MM-DD, YYYY/MM/DD, or YYYYMMDD"
    )


def seaice_concentration_url(
    date: dt.date,
    *,
    region: str = "NP",
    orbit: str = "D",
    base_url: str = DEFAULT_BASE_URL,
) -> str:
    """Return the VISHOP image URL for sea-ice concentration."""
    region = region.upper()
    orbit = orbit.upper()
    ymd = date.strftime("%Y%m%d")
    ym = date.strftime("%Y%m")
    base_url = base_url.rstrip("/")

    if date >= dt.date(2012, 7, 3):
        filename = f"AM2SI{ymd}{orbit}_IC0_{region}.png"
    elif date == dt.date(2012, 7, 2):
        filename = f"AM2SI{ymd}IC0_{region}.png"
    elif date >= dt.date(2011, 10, 4):
        filename = f"WNDSI{ymd}{orbit}_IC0_{region}.png"
    elif date >= dt.date(2002, 6, 1):
        filename = f"P1AME{ymd}{orbit}_IC0_{region}.png"
    elif date >= dt.date(1979, 1, 2):
        filename = f"JASMES_CLIMATE_IC1_{ymd}_{region}.png"
    else:
        raise ValueError("VISHOP sea-ice concentration images start at 1979-01-02")

    return f"{base_url}/data/jaxa/data/{ym}/{filename}"


def wind_overlay_url(
    date: dt.date,
    *,
    region: str = "NP",
    base_url: str = DEFAULT_BASE_URL,
) -> str:
    """Return the VISHOP GPV wind overlay URL."""
    region = region.upper()
    ymd = date.strftime("%Y%m%d")
    ym = date.strftime("%Y%m")
    base_url = base_url.rstrip("/")
    return f"{base_url}/data/GPV/WIND/{ym}/GPV{ymd}_WIND_{region}.png"


def download_file(url: str, dest: Path, *, timeout: float = 30.0) -> Path:
    """Download a URL to dest."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    request = Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urlopen(request, timeout=timeout) as response:
            dest.write_bytes(response.read())
    except HTTPError as exc:
        raise RuntimeError(f"download failed ({exc.code}) for {url}") from exc
    except URLError as exc:
        raise RuntimeError(f"download failed for {url}: {exc.reason}") from exc
    return dest


def composite_wind_overlay(base_path: Path, wind_path: Path, out_path: Path) -> Path:
    """Alpha-composite a VISHOP wind overlay on top of a sea-ice image."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(base_path) as base_img, Image.open(wind_path) as wind_img:
        base = base_img.convert("RGBA")
        wind = wind_img.convert("RGBA")
        if wind.size != base.size:
            wind = wind.resize(base.size, Image.Resampling.LANCZOS)
        Image.alpha_composite(base, wind).save(out_path)
    return out_path


def download_ads_seaice_images(
    date: dt.date,
    *,
    out_dir: Path | str = "outputs",
    region: str = "NP",
    orbit: str = "D",
    base_url: str = DEFAULT_BASE_URL,
    timeout: float = 30.0,
    keep_wind_overlay: bool = False,
) -> dict[str, Path]:
    """Download sea-ice concentration and a wind-overlaid composite.

    Returns a dict with at least:
        seaice: sea-ice concentration PNG path
        composite: sea-ice + wind overlay PNG path

    If keep_wind_overlay is True, the dict also includes:
        wind: downloaded wind overlay PNG path
    """
    out_dir = Path(out_dir)
    region = region.upper()
    orbit = orbit.upper()
    ymd = date.strftime("%Y%m%d")
    stem = f"ads_seaice_concentration_{ymd}_{orbit}_{region}"

    seaice_path = out_dir / f"{stem}.png"
    wind_path = out_dir / f"ads_wind_overlay_{ymd}_{region}.png"
    composite_path = out_dir / f"{stem}_with_wind.png"

    download_file(
        seaice_concentration_url(date, region=region, orbit=orbit, base_url=base_url),
        seaice_path,
        timeout=timeout,
    )
    download_file(
        wind_overlay_url(date, region=region, base_url=base_url),
        wind_path,
        timeout=timeout,
    )
    composite_wind_overlay(seaice_path, wind_path, composite_path)

    result = {"seaice": seaice_path, "composite": composite_path}
    if keep_wind_overlay:
        result["wind"] = wind_path
    else:
        wind_path.unlink(missing_ok=True)
    return result


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Download an ADS VISHOP sea-ice concentration image and save a "
            "second image with the GPV wind overlay composited on top."
        )
    )
    parser.add_argument("date", type=parse_date, help="target date: YYYY-MM-DD or YYYYMMDD")
    parser.add_argument("--out-dir", type=Path, default=Path("outputs"), help="output directory")
    parser.add_argument("--region", default="NP", choices=("NP", "SP"), help="NP=Arctic, SP=Antarctic")
    parser.add_argument("--orbit", default="D", choices=("D", "A"), help="D=Descend, A=Ascend")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="VISHOP base URL")
    parser.add_argument("--timeout", type=float, default=30.0, help="download timeout in seconds")
    parser.add_argument(
        "--keep-wind-overlay",
        action="store_true",
        help="also keep the raw wind overlay PNG",
    )
    return parser


def main() -> int:
    args = build_arg_parser().parse_args()
    paths = download_ads_seaice_images(
        args.date,
        out_dir=args.out_dir,
        region=args.region,
        orbit=args.orbit,
        base_url=args.base_url,
        timeout=args.timeout,
        keep_wind_overlay=args.keep_wind_overlay,
    )
    for name, path in paths.items():
        print(f"{name}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
