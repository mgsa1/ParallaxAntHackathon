"""Make the print folder for the USB stick from one build, check it, and copy it to the stick.

Usage (from the repo root):
    cad/.venv/bin/python cad/tools/usb_package.py                       # check the build, make the folder locally
    cad/.venv/bin/python cad/tools/usb_package.py --usb /Volumes/STICK  # same, then copy to the stick and verify
Options: --config NAME (default: config_name in cad/params.json), --parts a,b,c (default: every printed part
and spare), --team, --contact, --material, --eject, --force (package even if a check fails; the README says so).

Checks before anything is copied (each failure stops the run unless --force):
  - the build is newer than params.json, the config file and the generator code (cad/turbine, cad/build.py);
  - report.json: no clashes, every printed part one valid solid, nozzle bore fully enclosed;
  - every STL: closed mesh with consistent faces, and its volume within 0.5 % of the CAD volume.
On the stick every file is read back and compared by SHA-256.
"""
import argparse, datetime, hashlib, json, os, pathlib, shutil, subprocess, sys

import numpy as np

CAD = pathlib.Path(__file__).resolve().parents[1]
GENERATOR_CODE = [CAD / "build.py", *sorted((CAD / "turbine").glob("*.py"))]
VOLUME_TOL = 0.005  # STL against CAD volume; the STL is tessellated at 0.02 mm


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_stl(path):
    """Read a binary STL; return triangle count, closed-mesh verdict, volume (mm3) and bounding box size (mm)."""
    data = path.read_bytes()
    n = int.from_bytes(data[80:84], "little")
    if len(data) != 84 + 50 * n:
        return {"ok": False, "why": "not a binary STL, or truncated (a build may still be writing it)"}
    rec = np.frombuffer(data, offset=84, count=n, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    tri = rec["v"].astype(np.float64)
    _, idx = np.unique(rec["v"].reshape(-1, 3), axis=0, return_inverse=True)
    idx = idx.reshape(-1, 3)
    degenerate = int(np.sum((idx[:, 0] == idx[:, 1]) | (idx[:, 1] == idx[:, 2]) | (idx[:, 0] == idx[:, 2])))
    keep = idx[~((idx[:, 0] == idx[:, 1]) | (idx[:, 1] == idx[:, 2]) | (idx[:, 0] == idx[:, 2]))]
    directed = np.concatenate([keep[:, [0, 1]], keep[:, [1, 2]], keep[:, [2, 0]]])
    key = directed[:, 0].astype(np.int64) * (idx.max() + 1) + directed[:, 1]
    rev = directed[:, 1].astype(np.int64) * (idx.max() + 1) + directed[:, 0]
    uniq, counts = np.unique(key, return_counts=True)
    doubled = int(np.sum(counts > 1))                       # same edge twice in one direction: flipped or non-manifold
    unmatched = int(np.sum(~np.isin(rev, key)))             # edge with no partner: hole in the mesh
    v0, v1, v2 = tri[:, 0], tri[:, 1], tri[:, 2]
    volume = float(np.einsum("ij,ij->i", v0, np.cross(v1, v2)).sum() / 6.0)
    pts = tri.reshape(-1, 3)
    return {"ok": doubled == 0 and unmatched == 0 and volume > 0, "triangles": n, "degenerate": degenerate,
            "open_edges": unmatched, "doubled_edges": doubled, "volume_mm3": volume,
            "bbox_mm": (pts.max(0) - pts.min(0)).round(2).tolist(),
            "why": "" if doubled == 0 and unmatched == 0 and volume > 0 else
            f"{unmatched} open edges, {doubled} doubled edges, volume {volume:.0f} mm3"}


def volume_info(path):
    """diskutil facts for a mount point, or {} if diskutil does not know it."""
    try:
        import plistlib
        out = subprocess.run(["diskutil", "info", "-plist", str(path)], capture_output=True, check=True).stdout
        return plistlib.loads(out)
    except Exception:
        return {}


def list_volumes():
    rows = []
    for v in sorted(pathlib.Path("/Volumes").iterdir()):
        if not os.path.ismount(v) or os.path.realpath(v) == "/":
            continue
        info = volume_info(v)
        rows.append((v, info.get("FilesystemName", "?"), "writable" if info.get("WritableVolume") else "read-only",
                     "internal" if info.get("Internal") else "external",
                     "disk image" if info.get("VirtualOrPhysical") == "Virtual" or "image" in str(info.get("BusProtocol", "")).lower()
                     else info.get("BusProtocol", "?")))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config")
    ap.add_argument("--usb", help="mount point of the stick, e.g. /Volumes/STICK")
    ap.add_argument("--parts", help="comma-separated part names; default every printed part and spare")
    ap.add_argument("--team", default="", help="team name; goes in the folder name, the file names and the README")
    ap.add_argument("--contact", default="", help="name and phone for the print operator; goes in the README")
    ap.add_argument("--material", default="Nylon 12, SLS")
    ap.add_argument("--eject", action="store_true", help="eject the stick after a verified copy")
    ap.add_argument("--force", action="store_true", help="package even if a check fails (marked in the README)")
    args = ap.parse_args()

    config = args.config or json.loads((CAD / "params.json").read_text())["config_name"]
    out = CAD / "out" / config
    report_path = out / "report.json"
    if not report_path.exists():
        sys.exit(f"No build found: {report_path}. Run cad/build.py first.")
    report = json.loads(report_path.read_text())
    report_mtime = report_path.stat().st_mtime

    problems = []

    # 1. Is the build newer than every input?
    inputs = [CAD / "params.json", *GENERATOR_CODE]
    cfg_file = CAD / "configs" / f"{config}.json"
    if cfg_file.exists():
        inputs.append(cfg_file)
    newer = [str(p.relative_to(CAD)) for p in inputs if p.stat().st_mtime > report_mtime + 1]
    if newer:
        problems.append("Build is older than its inputs (rebuild, or a build is running): " + ", ".join(newer))

    # 2. Report verdicts
    if report.get("interferences"):
        problems.append(f"Clashes in the report: {report['interferences']}")
    noz = report.get("nozzle_enclosure", {})
    if not noz.get("all_closed", False):
        w = noz.get("worst", {})
        problems.append(f"Nozzle bore is NOT fully enclosed (worst station s = {w.get('s_mm')} mm, "
                        f"{100 * w.get('enclosed', 0):.2f} % of the wall present): air leaks into the chamber before the throat")

    parts = {p["part"]: p for p in report["parts"]}
    printable = [n for n, p in parts.items() if p["kind"] in ("printed", "spare")]
    wanted = [s.strip() for s in args.parts.split(",")] if args.parts else printable
    for n in wanted:
        if n not in printable:
            sys.exit(f"'{n}' is not a printed part of {config}. Printed parts: {', '.join(printable)}")
        p = parts[n]
        if p["solids"] != 1 or not p["valid"]:
            problems.append(f"{n}: {p['solids']} solids, valid={p['valid']}")

    # 3. STL meshes against the CAD
    meshes = {}
    for n in wanted:
        stl = out / "stl" / f"{n}.stl"
        if not stl.exists():
            problems.append(f"{n}: no STL at {stl}")
            continue
        if stl.stat().st_mtime < report_mtime - 600:
            problems.append(f"{n}: STL is older than the report by more than 10 min")
        m = check_stl(stl)
        meshes[n] = m
        if not m["ok"]:
            problems.append(f"{n}: STL mesh not closed: {m['why']}")
            continue
        cad_mm3 = parts[n]["volume_cm3"] * 1000.0
        dev = m["volume_mm3"] / cad_mm3 - 1.0
        m["volume_dev"] = dev
        if abs(dev) > VOLUME_TOL:
            problems.append(f"{n}: STL volume {m['volume_mm3'] / 1000:.2f} cm3 against CAD {parts[n]['volume_cm3']} cm3 ({100 * dev:+.2f} %)")

    print(f"Config {config}, build {report.get('generated')}, {len(wanted)} parts")
    for n in wanted:
        m = meshes.get(n, {})
        if m.get("ok"):
            print(f"  {n:28s} {m['triangles']:7d} triangles, closed, {m['volume_mm3'] / 1000:7.2f} cm3 "
                  f"({100 * m.get('volume_dev', 0):+.2f} % vs CAD), {' x '.join(f'{x:.1f}' for x in m['bbox_mm'])} mm")
    if problems:
        print("\nCHECKS FAILED:")
        for p in problems:
            print("  - " + p)
        if not args.force:
            sys.exit("\nNothing packaged. Fix the build, or pass --force to package anyway (the README will list these failures).")
        print("\n--force given: packaging anyway; the README lists these failures.\n")

    # 4. Build the folder locally
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M")
    team = "".join(c if c.isalnum() or c in "-_" else "_" for c in args.team).strip("_")
    prefix = f"{team}_" if team else ""
    folder_name = f"{prefix}HACKALLAX_{config}_{stamp}"
    local = out / "usb" / folder_name
    if local.exists():
        shutil.rmtree(local)
    (local / "STL").mkdir(parents=True)
    (local / "STEP").mkdir()

    files = []
    for n in wanted:
        for sub, ext in (("STL", "stl"), ("STEP", "step")):
            src = out / ext.lower() / f"{n}.{ext}"
            if src.exists():
                dst = local / sub / f"{prefix}{n}.{ext}"
                shutil.copyfile(src, dst)
                files.append(dst)
    pv = out / "preview"
    if pv.exists() and any(pv.iterdir()):
        (local / "PICTURES").mkdir()
        for f in sorted(pv.iterdir()):
            if f.suffix.lower() in (".svg", ".png"):
                shutil.copyfile(f, local / "PICTURES" / f.name)
                files.append(local / "PICTURES" / f.name)

    # Report must not have changed while we copied (another session rebuilding)
    if report_path.stat().st_mtime != report_mtime:
        shutil.rmtree(local)
        sys.exit("The build changed while packaging (a rebuild finished). Run again.")

    P = report["parameters"]
    notes = {
        "rotor_wheel": "Turbine wheel with the gear pinion printed on. 81 thin blades (1.0 mm edges). "
                       "Two 608 bearings press into its bore on small crush ribs: please keep the bore free of powder.",
        "housing": "Turbine casing. Has a printed 1/4 in NPT internal thread and a 2.7 mm nozzle bore: "
                   "please blow both clear of powder. The 150 mm face bolts to the test stand: keep it flat.",
        "cover": "Front cover, 16 mm thin and 234 mm wide: please orient it to keep it flat.",
        "output_gear": "Gear with a spline socket that slides onto the test-stand hub: keep the socket clear of powder.",
        "axle_sleeve": "Small spacer tube, 11.5 mm across. Easy to lose in the powder.",
    }
    for n in wanted:
        if n.startswith("SPARE_output_gear_plus"):
            extra = int(n.rsplit("plus", 1)[1]) / 100.0
            notes[n] = (f"Spare output gear, socket {extra:.2f} mm looser per face. Print if there is room. "
                        f"Looks the same as output_gear: tell them apart by the spline slot width, "
                        f"{P['socket_slot_width'] + 2 * extra:.2f} mm (output_gear: {P['socket_slot_width'] + 2 * P['socket_extra_clearance']:.2f} mm).")
    lines = [
        "HACKALLAX AIR MOTOR - PARTS TO PRINT",
        "=" * 60,
        f"Team:      {args.team}" if args.team else "Team:      ",
        f"Contact:   {args.contact}" if args.contact else "Contact:   ",
        f"Material:  {args.material}",
        "Units:     millimetres. Files are at true size; apply the printer's usual material scaling.",
        f"Design:    {config} (built {report.get('generated')}), packaged {datetime.datetime.now():%Y-%m-%d %H:%M}",
        "",
        "Parts sit where they are in the assembly, not laid out for printing: orient and pack freely.",
        "STL/ is for slicing. STEP/ is the same geometry as exact CAD, if your software prefers it.",
        "PICTURES/ shows the assembled engine, to help recognise the parts.",
        "",
        f"{'File':40s} {'Qty':>3s} {'Size (mm)':>22s} {'Volume (cm3)':>13s}",
        "-" * 82,
    ]
    total = 0.0
    for n in wanted:
        p = parts[n]
        total += p["volume_cm3"]
        size = " x ".join(f"{x:.1f}" for x in p["bbox_mm"])
        lines.append(f"{prefix + n + '.stl':40s} {1:>3d} {size:>22s} {p['volume_cm3']:>13.2f}")
    lines += ["-" * 82, f"{'Total solid volume':40s} {'':>3s} {'':>22s} {total:>13.2f}", "", "Notes per part:"]
    for n in wanted:
        if n in notes:
            lines.append(f"  {prefix}{n}: {notes[n]}")
    if problems:
        lines += ["", "WARNING - THESE CHECKS FAILED WHEN THIS FOLDER WAS MADE (packaged with --force):"]
        lines += [f"  - {p}" for p in problems]
    lines += ["", "SHA256SUMS.txt lists a checksum for every file."]
    (local / "README.txt").write_text("\r\n".join(lines) + "\r\n")  # CRLF so Windows Notepad shows it right
    files.append(local / "README.txt")

    sums = [(sha256(f), f.relative_to(local).as_posix()) for f in sorted(files)]
    (local / "SHA256SUMS.txt").write_text("".join(f"{h}  {r}\n" for h, r in sums))
    size_mb = sum(f.stat().st_size for f in local.rglob("*") if f.is_file()) / 1e6
    print(f"Folder made: {local} ({size_mb:.1f} MB, {len(sums)} files)")

    # 5. Copy to the stick
    if not args.usb:
        print("\nNo --usb given. Volumes seen now:")
        rows = list_volumes()
        for v, fs, rw, where, bus in rows:
            print(f"  {str(v):40s} {fs:10s} {rw:9s} {where:8s} {bus}")
        if not rows:
            print("  (none besides the startup disk)")
        print("Plug the stick in, then run again with --usb /Volumes/<NAME>.")
        return

    usb = pathlib.Path(args.usb)
    if not (str(usb).startswith("/Volumes/") and os.path.ismount(usb)) or os.path.realpath(usb) == "/":
        sys.exit(f"{usb} is not a mounted volume under /Volumes.")
    info = volume_info(usb)
    if info.get("Internal") and info.get("VirtualOrPhysical") != "Virtual":
        sys.exit(f"{usb} is an internal disk, not a USB stick.")
    if not os.access(usb, os.W_OK) or info.get("WritableVolume") is False:
        sys.exit(f"{usb} is read-only.")
    free = shutil.disk_usage(usb).free / 1e6
    if free < size_mb * 1.1:
        sys.exit(f"{usb} has {free:.0f} MB free, {size_mb:.0f} MB needed.")
    dest = usb / folder_name
    if dest.exists():
        sys.exit(f"{dest} already exists on the stick. Nothing overwritten.")

    for f in sorted(local.rglob("*")):
        if f.is_file():
            d = dest / f.relative_to(local)
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, d)  # data only: no macOS ._ metadata files on FAT/exFAT sticks
    subprocess.run(["dot_clean", "-m", str(dest)], capture_output=True)
    os.sync()

    bad = [r for h, r in sums if not (dest / r).exists() or sha256(dest / r) != h]
    extra = [p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file()
             and p.relative_to(dest).as_posix() not in {r for _, r in sums} | {"SHA256SUMS.txt"}]
    if bad:
        sys.exit(f"COPY FAILED: {len(bad)} files differ on the stick: {bad}")
    print(f"Copied and verified on the stick: {dest} ({len(sums)} files, all checksums match)")
    if extra:
        print(f"  Extra files on the stick folder (not ours): {extra}")
    if args.eject:
        r = subprocess.run(["diskutil", "eject", str(usb)], capture_output=True, text=True)
        print(r.stdout.strip() or r.stderr.strip())
    else:
        print(f"Eject before unplugging: diskutil eject '{usb}'  (or pass --eject)")


if __name__ == "__main__":
    main()
