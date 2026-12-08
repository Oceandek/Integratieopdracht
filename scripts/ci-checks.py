#!/usr/bin/env python3
"""PixelPeak CI-checks (uitbreiding p13): automatisch controleren dat de configuratie in Git
de afspraken uit de opdracht volgt. Leest alleen bestanden in de repo, raakt geen VM.

Gebruik: python3 scripts/ci-checks.py        (exitcode 1 bij minstens een FAIL)
Zie docs/operations/ci-checks.md voor wat elke check afdwingt en waarom.
"""
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
fouten = []


def fail(check, msg):
    fouten.append(f"FAIL [{check}] {msg}")


def ok(check, msg):
    print(f"ok   [{check}] {msg}")


# Vaste gegevens uit het IP-plan (docs/network/ip-plan.md)
LAB_IP = {"edge01": "10.20.27.151", "media01": "10.20.27.152", "game01": "10.20.27.153"}
IP_TO_VM = {ip: vm for vm, ip in LAB_IP.items()}
# Bewuste, gedocumenteerde uitzonderingen. Elke uitzondering hier moet ook in ci-checks.md staan.
POORT_ZONDER_IP = {("game01", "minecraft", "25565:25565")}      # F07: Minecraft op alle adressen, Tailscale beslist remote (F08)
HOST_NETWORK = {("edge01", "dns")}                               # CoreDNS bindt zelf op het lab- en Tailscale-adres
ROUTER_ZONDER_HEADERS = {"protected-outpost"}                   # loginpad van de outpost, bewust zonder middlewares
BESCHERMDE_ROUTERS = {"admin", "map"}                           # moeten forward auth hebben (p6.9, p6.10)
HEADER_MW = {"security-headers", "security-headers-jellyfin"}


def git_bestanden():
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    return [p for p in out.decode().split("\0") if p]


# ---------------------------------------------------------------- 1. secrets (p10)
SECRET_PATRONEN = [
    # zelfde regels als scripts/pre-commit, maar nu afgedwongen op GitHub.
    # Toegelaten waarden: CHANGE_ME, <placeholder>, ${VAR}, ... en NEP... (nepwaarden in tests, ADR 0006)
    ("Tailscale-key", r"tskey-[a-z]+-[A-Za-z0-9]{6}"),
    ("invite-token", r"itoken=[0-9a-f-]{8}"),
    ("client_secret", r"client_secret[\"' ]*[:=][\"' ]*[A-Za-z0-9]{16}"),
    ("private key", r"BEGIN [A-Z ]*PRIVATE KEY"),
    ("wachtwoord of token in env", r"(PASS|PASSWORD|SECRET|SECRET_KEY|TOKEN|KEY)=(?!NEP|CHANGE_ME)[^<$.\s`\"']"),
    # extra uit p10: sessiecookies van Authentik en JWT's
    ("Authentik-cookie", r"authentik_(session|proxy_[0-9a-f]+)=[A-Za-z0-9._-]{16}"),
    ("JWT", r"eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
]


# deze twee bestanden bevatten de patronen zelf
PATROON_BESTANDEN = {"scripts/pre-commit", "scripts/ci-checks.py"}


def check_secrets(bestanden):
    env = [p for p in bestanden if re.search(r"(^|/)\.env$", p)]
    for p in env:
        fail("secrets", f"{p}: een .env-bestand hoort niet in Git (alleen .env.example)")
    gevonden = 0
    for p in bestanden:
        pad = ROOT / p
        if p in PATROON_BESTANDEN or not pad.is_file() or pad.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".pdf", ".ico"}:
            continue
        try:
            tekst = pad.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for nr, regel in enumerate(tekst.splitlines(), 1):
            for naam, pat in SECRET_PATRONEN:
                if re.search(pat, regel, re.IGNORECASE):
                    gevonden += 1
                    fail("secrets", f"{p}:{nr}: mogelijk {naam} (waarde niet getoond)")
    if not env and not gevonden:
        ok("secrets", f"{len(bestanden)} bestanden: geen .env en geen secretpatronen")


# ---------------------------------------------------------------- 2. Compose (p6.2, p6.3)
def poorten_van(vm, naam, svc):
    for p in svc.get("ports", []) or []:
        yield str(p)


def check_compose():
    gepubliceerd = {vm: set() for vm in LAB_IP}
    for vm in LAB_IP:
        f = ROOT / vm / "compose.yml"
        data = yaml.safe_load(f.read_text(encoding="utf-8"))
        for naam, svc in (data.get("services") or {}).items():
            waar = f"{vm}/{naam}"
            image = str(svc.get("image", ""))
            tag = image.rsplit("/", 1)[-1]
            if ":" not in tag or tag.endswith(":latest") or tag.endswith(":"):
                fail("compose", f"{waar}: image '{image}' zonder vaste tag (geen latest)")
            if svc.get("privileged"):
                fail("compose", f"{waar}: privileged: true")
            for v in svc.get("volumes", []) or []:
                if "docker.sock" in str(v):
                    fail("compose", f"{waar}: docker.sock gemount")
            if svc.get("network_mode") == "host" and (vm, naam) not in HOST_NETWORK:
                fail("compose", f"{waar}: network_mode host (niet in de lijst met uitzonderingen)")
            if "mem_limit" not in svc:
                fail("compose", f"{waar}: geen mem_limit (resource-budget)")
            for p in poorten_van(vm, naam, svc):
                if (vm, naam, p) in POORT_ZONDER_IP:
                    continue
                m = re.fullmatch(r"(\$\{[^}]*\}|[\d.]+):(\d+):(\d+)(/(tcp|udp))?", p)
                if not m:
                    fail("compose", f"{waar}: poort '{p}' zonder IP: luistert op alle adressen")
                    continue
                host_ip, hostpoort = m.group(1), m.group(2)
                if host_ip == LAB_IP[vm]:
                    gepubliceerd[vm].add(int(hostpoort))
                elif vm == "edge01" and re.fullmatch(r"\$\{[A-Z_]*TS_IP(:\?[^}]*)?\}", host_ip):
                    pass  # Tailscale-adres van edge01 uit .env (entrypoint tailnet); op andere VM's niet toegelaten
                else:
                    fail("compose", f"{waar}: poort '{p}' op een ander adres dan het labadres {LAB_IP[vm]}")
    if not any(f.startswith("FAIL [compose]") for f in fouten):
        ok("compose", "vaste tags, mem_limit, geen privileged/docker.sock, elke poort op een vast IP")
    return gepubliceerd


# ---------------------------------------------------------------- 3. nftables (p6.3)
def nft_backend_set(tekst):
    m = re.search(r"set backend_tcp\s*\{[^}]*elements\s*=\s*\{([^}]*)\}", tekst)
    return {int(x) for x in re.findall(r"\d+", m.group(1))} if m else set()


def check_nftables(gepubliceerd):
    backend = {}
    for vm in LAB_IP:
        f = f"{vm}/nftables.conf"
        tekst = (ROOT / f).read_text(encoding="utf-8")
        if "flush ruleset" in re.sub(r"#.*", "", tekst):
            fail("nftables", f"{f}: 'flush ruleset' wist ook de tabellen van Docker en Tailscale")
        if not re.search(r"chain input\s*\{[^}]*hook input[^}]*policy drop;", tekst):
            fail("nftables", f"{f}: chain input zonder 'policy drop' (deny by default)")
        backend[vm] = nft_backend_set(tekst)
        if vm != "edge01":
            # elke backendpoort op het labadres moet in @backend_tcp zitten, en die set mag alleen edge01 door
            te_open = gepubliceerd[vm] - backend[vm]
            if te_open:
                fail("nftables", f"{f}: gepubliceerde poort(en) {sorted(te_open)} niet in @backend_tcp: rechtstreeks bereikbaar")
            if not re.search(r"tcp dport @backend_tcp ip saddr != \$EDGE [^\n]*drop", tekst):
                fail("nftables", f"{f}: geen drop voor @backend_tcp vanaf iets anders dan edge01")
    if not any(f.startswith("FAIL [nftables]") for f in fouten):
        ok("nftables", "policy drop op input, geen flush ruleset, backendpoorten alleen vanaf edge01")
    return backend


# ---------------------------------------------------------------- 4. Traefik (p6.5, p6.9)
TRAEFIK_EXT = {".yml", ".yaml", ".toml"}   # wat de file provider laadt (ook in submappen)


def laad_dynamic():
    """Alle dynamic config samenvoegen zoals Traefik ze laadt: elk .yml/.yaml/.toml-bestand in
    dynamic/ en de submappen (providers.file.directory in traefik.yml)."""
    d = ROOT / "edge01/traefik/dynamic"
    http = {"routers": {}, "middlewares": {}, "services": {}}
    waar = {}
    geladen = []
    for p in sorted(x for x in d.rglob("*") if x.is_file()):
        rel = p.relative_to(ROOT).as_posix()
        if p.suffix.lower() not in TRAEFIK_EXT:
            continue                                   # Traefik negeert dit bestand ook
        if p.suffix.lower() == ".toml":
            fail("traefik", f"{rel}: TOML wordt niet gecontroleerd, gebruik YAML")
            continue
        try:
            data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError:
            fail("traefik", f"{rel}: geen geldige YAML")
            continue
        geladen.append(rel)
        for proto in ("tcp", "udp"):
            if proto in data:
                fail("traefik", f"{rel}: {proto}-routers gaan buiten de security headers en forward auth om (geen afspraak)")
        for soort, items in ((data.get("http") or {}).items()):
            if soort not in http:
                continue
            for naam, v in (items or {}).items():
                if naam in http[soort]:
                    fail("traefik", f"{rel}: {soort} '{naam}' staat ook in {waar[(soort, naam)]} (Traefik weigert dubbele namen)")
                    continue
                http[soort][naam] = v
                waar[(soort, naam)] = rel
    return http, geladen


def check_traefik(backend):
    http, geladen = laad_dynamic()
    routers, mws, services = http["routers"], http["middlewares"], http["services"]
    strip = (mws.get("strip-identity-headers") or {}).get("headers", {}).get("customRequestHeaders", {})
    for h in ("X-Authentik-Username", "X-Authentik-Groups"):
        if strip.get(h, None) != "":
            fail("traefik", f"strip-identity-headers verwijdert {h} niet")
    for naam, r in routers.items():
        r = r or {}
        m = [x[:-5] if x.endswith("@file") else x for x in (r.get("middlewares") or [])]
        for x in m:
            if x not in mws:
                fail("traefik", f"router {naam}: middleware '{x}' bestaat niet")
        if naam not in ROUTER_ZONDER_HEADERS and not HEADER_MW & set(m):
            fail("traefik", f"router {naam}: geen security headers (p6.5)")
        if naam in BESCHERMDE_ROUTERS and "authentik-forward" not in m:
            fail("traefik", f"router {naam}: geen forward auth (beschermde dienst)")
        if "authentik-forward" in m:
            i = m.index("authentik-forward")
            if m[0] != "strip-identity-headers":
                fail("traefik", f"router {naam}: strip-identity-headers moet eerst (IAM-02)")
            if not HEADER_MW & set(m[:i]):
                fail("traefik", f"router {naam}: security headers moeten voor authentik-forward (fix #123)")
        if r.get("service") not in services:
            fail("traefik", f"router {naam}: service '{r.get('service')}' bestaat niet")
    for naam, s in services.items():
        for srv in (s or {}).get("loadBalancer", {}).get("servers", []):
            m = re.fullmatch(r"http://([\d.]+):(\d+)/?", srv.get("url", ""))
            if not m or m.group(1) not in IP_TO_VM:
                fail("traefik", f"service {naam}: url {srv.get('url')} is geen backend uit het IP-plan")
                continue
            vm, poort = IP_TO_VM[m.group(1)], int(m.group(2))
            if poort not in backend.get(vm, set()):
                fail("traefik", f"service {naam}: {vm}:{poort} staat niet in @backend_tcp van {vm} (firewall laat edge01 er niet door)")
    if not any(f.startswith("FAIL [traefik]") for f in fouten):
        ok("traefik", f"{len(geladen)} bestanden in dynamic/: security headers op elke route, strip -> headers -> forward auth op admin en map, backends kloppen met nftables")


bestanden = git_bestanden()
check_secrets(bestanden)
gep = check_compose()
be = check_nftables(gep)
check_traefik(be)
for f in fouten:
    print(f)
print(f"\n{len(fouten)} fout(en)")
sys.exit(1 if fouten else 0)
