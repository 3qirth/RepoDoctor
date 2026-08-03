from concurrent.futures import ThreadPoolExecutor
from functools import partial

import httpx
from packaging.version import Version

from ..models import Check
from ..workspace import Workspace
from .manifests import collect
from .registry import advisories, latest


def analyze(w: Workspace) -> Check:
    check = Check(name="dependencies")
    found = collect(w, check)
    if not found:
        check.unknown("No exact versions available to check.")
        return check
    if w.offline:
        check.unknown("Offline. Registry versions and vulnerabilities unknown.")
        return check
    pins = sorted(found)[:50]
    if len(found) > len(pins):
        check.unknown("Checked only the first 50 distinct pins.")
    with httpx.Client(timeout=5, follow_redirects=False, trust_env=False) as client:
        with ThreadPoolExecutor(max_workers=6) as pool:
            updates = pool.map(partial(latest, client), pins)
            matches = advisories(client, pins)
            if matches is None:
                check.unknown("OSV unavailable or incomplete. Vulnerability status unknown.")
            for i, (pin, version) in enumerate(zip(pins, updates, strict=True)):
                path = found[pin]
                if version is None:
                    check.unknown(f"Latest version unknown for {pin.name}.")
                elif Version(version) > Version(pin.version):
                    check.add(
                        "outdated",
                        "low",
                        f"{pin.name} {pin.version} has an update",
                        "The registry lists a newer version.",
                        "Review release notes and test version " + version + ".",
                        path,
                    )
                for key in matches[i] if matches else []:
                    check.add(
                        "advisory",
                        "high",
                        f"{pin.name} {pin.version} matches {key}",
                        "OSV lists this exact version as affected. Reachability is unknown.",
                        f"Review https://osv.dev/vulnerability/{key} and test a fixed version.",
                        path,
                    )
    return check
