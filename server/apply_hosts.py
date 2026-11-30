#!/usr/bin/env python3
"""只修改 NPS hosts.json：为 /QSICK 增加两条本地代理路由，不动 systemd。"""

from __future__ import annotations

import json
import shutil
import sys
from copy import deepcopy
from datetime import datetime
from pathlib import Path

STORE = Path("/etc/nps/conf/hosts.json")
TARGET = "127.0.0.1:8790"
ROUTES = [
    ("www.sickcc.online", "/QSICK", "QSICK official site"),
    ("sickcc.online", "/QSICK", "QSICK official site"),
]


def main() -> int:
    data = json.loads(STORE.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not data:
        print("unexpected hosts store", file=sys.stderr)
        return 1
    backup = STORE.with_suffix(f".json.bak-qsick-{datetime.now():%Y%m%d-%H%M%S}")
    shutil.copy2(STORE, backup)
    print("backup:", backup)

    template = next((e for e in data if (e.get("Target") or {}).get("LocalProxy")), data[0])
    next_id = max(int(e.get("Id", 0)) for e in data) + 1
    changed = False
    for host, location, remark in ROUTES:
        existing = next((e for e in data if e.get("Host") == host and e.get("Location") == location), None)
        target = {"TargetStr": TARGET, "TargetArr": [TARGET], "LocalProxy": True, "ProxyProtocol": 0}
        if existing is not None:
            existing["Target"] = target
            existing["TargetIsHttps"] = False
            existing["IsClose"] = False
            existing["Remark"] = remark
            print("updated:", host, location)
            changed = True
            continue
        entry = deepcopy(template)
        entry["Id"] = next_id
        next_id += 1
        entry["Host"] = host
        entry["Location"] = location
        entry["Remark"] = remark
        entry["Scheme"] = "all"
        entry["TargetIsHttps"] = False
        entry["Target"] = target
        entry["AutoSSL"] = False
        entry["AutoHttps"] = False
        entry["CertType"] = "none"
        entry["CertFile"] = ""
        entry["KeyFile"] = ""
        entry["RedirectURL"] = ""
        entry["PathRewrite"] = ""
        entry["NowConn"] = 0
        entry["Flow"] = {"ExportFlow": 0, "InletFlow": 0, "FlowLimit": 0, "TimeLimit": "0001-01-01T00:00:00Z"}
        data.append(entry)
        changed = True
        print("added:", host, location)

    STORE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    json.loads(STORE.read_text(encoding="utf-8"))
    print("hosts.json valid; entries:", len(data), "changed:", changed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
