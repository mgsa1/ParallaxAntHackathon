#!/usr/bin/env python3
"""Send a generated configuration to Onshape and check what arrived.

    python3 cad/onshape/push.py                      # the default configuration (cad/out/geared_r80)
    python3 cad/onshape/push.py --config direct_r140 # another configuration that has been built
    python3 cad/onshape/push.py --dry-run            # show what would be sent; makes no API call

What it does:
  1. The first time, creates ONE private Onshape document and remembers it in cad/onshape/state.json.
     It never touches any other document in the account.
  2. Uploads cad/out/<config>/assembly.step and asks Onshape to turn it into a Part Studio
     (one tab per configuration; pushing the same configuration again updates the same upload).
  3. Reads back the part names and volumes and compares them with cad/out/<config>/report.json.
  4. Saves a picture rendered by Onshape to cad/out/<config>/onshape_view.png.

About 10 API calls per push. Every call is logged in cad/onshape/api_calls.log.
"""
from __future__ import annotations

import argparse
import base64
import datetime
import hashlib
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from api import Onshape, OnshapeError  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
CAD = HERE.parent
STATE = HERE / "state.json"
DOCUMENT_NAME = "Hackallax impulse turbine (generated)"
ISO_VIEW = "0.612,0.612,0,0,-0.354,0.354,0.707,0,0.707,-0.707,0.707,0"   # isometric view matrix from the Onshape API guide
POLL_WAITS = [4, 6, 9, 13, 20, 30, 30, 30, 30, 30]                       # seconds between translation status checks


def now() -> str:
    return datetime.datetime.now().isoformat(timespec="seconds")


def load_state() -> dict:
    return json.loads(STATE.read_text()) if STATE.exists() else {"document": None, "pushes": {}}


def save_state(state: dict) -> None:
    STATE.write_text(json.dumps(state, indent=1) + "\n")


def wait_for_translation(client: Onshape, tid: str) -> dict:
    for wait in POLL_WAITS:
        time.sleep(wait)
        info = client.get(f"/translations/{tid}")
        if info.get("requestState") in ("DONE", "FAILED"):
            return info
    raise SystemExit(f"Translation {tid} still running after {sum(POLL_WAITS)} s. Run the push again later; nothing was lost.")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=None, help="name of a built configuration (a folder in cad/out); default: config_name in params.json")
    ap.add_argument("--dry-run", action="store_true", help="make no API call")
    ap.add_argument("--list", action="store_true", help="list the tabs of the generated document (one API call) and stop")
    ap.add_argument("--force", action="store_true", help="send even if Onshape already has this design")
    ap.add_argument("--no-picture", action="store_true", help="skip the picture (saves one API call)")
    args = ap.parse_args()

    if args.list:
        state = load_state()
        if not state["document"]:
            raise SystemExit("No document has been created yet.")
        known = {e["part_studio"]: f"Part Studio of '{c}'" for c, e in state["pushes"].items()}
        known.update({e["blob_element"]: f"uploaded file of '{c}'" for c, e in state["pushes"].items()})
        for el in Onshape().get(f"/documents/d/{state['document']['id']}/w/{state['document']['workspace']}/elements"):
            print(f"  {el.get('elementType', ''):<12} {el.get('name', ''):<32} {el['id']}  {known.get(el['id'], '')}")
        return 0

    config = args.config or json.loads((CAD / "params.json").read_text())["config_name"]
    out = CAD / "out" / config
    step, report_file = out / "assembly.step", out / "report.json"
    if not step.exists() or not report_file.exists():
        raise SystemExit(f"{out.relative_to(CAD.parent)} has no assembly.step / report.json. Run cad/build.py for this configuration first.")
    content = step.read_bytes()
    report = json.loads(report_file.read_text())
    local = {r["part"]: r["volume_cm3"] for r in report["parts"]}
    # fingerprint of the design, not of the file: a STEP file carries a time stamp, so its bytes change on every build
    digest = hashlib.sha256(json.dumps([report["parameters"], report["parts"]], sort_keys=True).encode()).hexdigest()

    state = load_state()
    previous = state["pushes"].get(config)
    filename = f"turbine_{config}.step"
    print(f"configuration: {config} | {len(local)} bodies | assembly.step {len(content) / 1e6:.2f} MB | design fingerprint {digest[:12]}")
    if previous and previous.get("design_fingerprint") == digest and not args.force:
        print("Onshape already has this design (same parameters and same part volumes as the last push). Nothing to do; use --force to send it anyway.")
        return 0
    if args.dry_run:
        print("dry run:", "would create the document" if not state["document"] else f"would reuse document {state['document']['id']}",
              "and", "update the earlier upload" if previous else "add a new upload", f"as '{filename}'")
        return 0

    client = Onshape()
    try:
        if not state["document"]:
            doc = client.post("/documents", {"name": DOCUMENT_NAME, "isPublic": False})
            state["document"] = {"id": doc["id"], "workspace": doc["defaultWorkspace"]["id"], "name": DOCUMENT_NAME, "created": now(),
                                 "url": f"{client.base}/documents/{doc['id']}/w/{doc['defaultWorkspace']['id']}"}
            save_state(state)
            print("created document:", state["document"]["url"])
        did, wid = state["document"]["id"], state["document"]["workspace"]

        fields = {"translate": "true", "flattenAssemblies": "true", "yAxisIsUp": "false", "storeInDocument": "true",
                  "importAppearances": "true", "notifyUser": "false", "encodedFilename": filename}
        target = f"/blobelements/d/{did}/w/{wid}" + (f"/e/{previous['blob_element']}" if previous else "")
        up = client.upload(target, filename, content, fields)
        blob, tid = up["id"], up.get("translationId")
        print(("updated" if previous else "uploaded"), "file tab", blob, "| translation", tid)
        if not tid:
            raise SystemExit("Onshape stored the file but did not start a translation. Open the document and use 'Import' on the file tab.")
        info = wait_for_translation(client, tid)
        if info["requestState"] != "DONE":
            raise SystemExit(f"Onshape could not translate the file: {info.get('failureReason')}")
        studios = info.get("resultElementIds") or []
        if studios:
            studio = studios[0]
        elif previous and previous.get("part_studio"):
            # Updating an earlier upload rewrites the Part Studio made from it and reports no new tab.
            # The read-back below proves whether the Part Studio really holds the new geometry.
            studio = previous["part_studio"]
        else:
            raise SystemExit("Translation finished but returned no Part Studio.")
        entry = {"blob_element": blob, "part_studio": studio, "pushed": now(), "design_fingerprint": digest,
                 "url": f"{client.base}/documents/{did}/w/{wid}/e/{studio}",
                 "superseded_part_studios": (previous or {}).get("superseded_part_studios", [])}
        if previous and previous.get("part_studio") not in (None, studio):
            entry["superseded_part_studios"].append(previous["part_studio"])
            print("NOTE: Onshape made a new Part Studio instead of updating the old one. The old tab is still in the document:", previous["part_studio"])
        state["pushes"][config] = entry
        save_state(state)

        # ---- read back and compare ----------------------------------------------------------
        parts = client.get(f"/parts/d/{did}/w/{wid}/e/{studio}")
        names = {q["partId"]: q["name"] for q in parts}
        mass = client.request("GET", f"/partstudios/d/{did}/w/{wid}/e/{studio}/massproperties", {"massAsGroup": "false"})
        remote = {}
        for part_id, body in (mass.get("bodies") or {}).items():
            volume = body.get("volume")
            if part_id in names and volume:
                remote[names[part_id]] = volume[0] * 1e6          # m^3 -> cm^3
        rows, ok = [], True
        for name, vol in local.items():
            got = remote.get(name)
            good = got is not None and abs(got - vol) <= max(0.002 * vol, 0.02)
            ok &= good
            rows.append({"part": name, "local_cm3": vol, "onshape_cm3": None if got is None else round(got, 2), "match": good})
        extra = sorted(set(names.values()) - set(local))
        entry["check"] = {"parts_in_onshape": len(names), "parts_expected": len(local), "all_volumes_match": ok and not extra,
                          "unexpected_parts": extra, "rows": rows}
        save_state(state)
        print(f"parts in Onshape: {len(names)} (expected {len(local)})")
        for r in rows:
            print(f"  {'ok ' if r['match'] else 'DIFF'} {r['part']:<18} local {r['local_cm3']:>8} cm3 | Onshape {r['onshape_cm3']} cm3")
        if extra:
            print("  parts Onshape has that the build does not:", extra)

        if not args.no_picture:
            view = client.request("GET", f"/partstudios/d/{did}/w/{wid}/e/{studio}/shadedviews",
                                  {"viewMatrix": ISO_VIEW, "outputWidth": 1200, "outputHeight": 900, "pixelSize": 0, "edges": "show", "showAllParts": "true"})
            images = view.get("images") or []
            if images:
                (out / "onshape_view.png").write_bytes(base64.b64decode(images[0]))
                print("picture from Onshape:", (out / "onshape_view.png").relative_to(CAD.parent))
        print("open:", entry["url"])
        print(f"API calls used by this push: {client.calls}")
        return 0 if entry["check"]["all_volumes_match"] else 2
    except OnshapeError as err:
        print(f"Onshape refused a request after {client.calls} calls: {err}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
