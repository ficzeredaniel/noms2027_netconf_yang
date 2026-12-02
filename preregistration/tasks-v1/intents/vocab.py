"""Approved verbalization table and term list in machine form (protokoll 3.3;
docs/verbalizacio-tervezet.md, D-56). Changing anything here after tasks-v1 is
a CLAUDE.md rule-1 change.
"""

from __future__ import annotations

import functools
import re
from pathlib import Path

# -- categorical values (identityref, enumeration) -----------------------------
# (leaf name, value as it appears in the instance) -> phrases accepted by the
# value-coverage gate. The first phrase is the one the generator is told to use.
CATEGORICAL: dict[tuple[str, str], list[str]] = {
    ("type", "ianaift:ethernetCsmacd"): ["Ethernet interface"],
    ("type", "ianaift:softwareLoopback"): ["loopback interface"],
    ("type", "rt:static"): ["static route"],
    ("special-next-hop", "blackhole"): ["silently discard", "blackhole"],
    ("special-next-hop", "unreachable"): ["ICMP destination unreachable"],
    ("special-next-hop", "prohibit"): ["ICMP administratively prohibited"],
    ("type", "acl:ipv4-acl-type"): ["IPv4 ACL"],
    ("type", "acl:ipv6-acl-type"): ["IPv6 ACL"],
    ("type", "acl:eth-acl-type"): ["Ethernet (MAC) ACL", "Ethernet ACL", "MAC ACL"],
    ("forwarding", "acl:accept"): ["permit", "accept"],
    ("forwarding", "acl:drop"): ["drop silently", "silently drop"],
    ("forwarding", "acl:reject"): ["reject"],
    ("type", "nat:basic-nat44"): ["basic NAT44"],
    ("type", "nat:napt44"): ["NAPT44"],
    ("type", "nat:dst-nat"): ["destination NAT"],
    ("type", "static"): ["static mapping"],
    ("port-allocation-type", "port-range-allocation"): ["port-range allocation"],
    ("user-authentication-order", "sys:radius"): ["RADIUS"],
    ("user-authentication-order", "sys:local-users"): ["local user database"],
    ("authentication-type", "sys:radius-chap"): ["CHAP"],
    ("association-type", "peer"): ["symmetric peer"],
    ("association-type", "pool"): ["pool"],
    ("bridge-type", "dot1q:customer-vlan-bridge"): ["customer VLAN bridge"],
    ("type", "dot1q:c-vlan-component"): ["C-VLAN component"],
    ("vlan-transmitted", "tagged"): ["tagged"],
    ("vlan-transmitted", "untagged"): ["untagged"],
    ("control-element", "forward"): ["forward"],
    ("control-element", "filter"): ["filter"],
    ("acceptable-frame", "admit-only-VLAN-tagged-frames"): ["accept only VLAN-tagged frames"],
    ("operation-name", "sched:set-gate-states"): ["sets the gate states", "set the gate states"],
}

ETHERTYPE_HEX = {
    "ipv4": "0x0800",
    "arp": "0x0806",
    "ipv6": "0x86DD",
    "lldp": "0x88CC",
    "mpls-unicast": "0x8847",
    "pppoe-discovery": "0x8863",
    "eap": "0x888E",
    "profinet": "0x8892",
}
ETHERTYPE_NAME = {
    "ipv4": "IPv4",
    "arp": "ARP",
    "ipv6": "IPv6",
    "lldp": "LLDP",
    "mpls-unicast": "MPLS unicast",
    "pppoe-discovery": "PPPoE discovery",
    "eap": "EAPOL",
    "profinet": "PROFINET",
}

# Units stated only in the schema description (no `units` statement); the
# verbalization table (D-56, section 4) gives them explicitly.
UNITS_FROM_DESCRIPTION = {
    "time-interval-value": "ns",
    "queue-max-sdu": "bytes",
    "admin-cycle-time-extension": "ns",
}
SCHEMA_UNIT_WORDS = {"octets": "bytes", "nanoseconds": "ns"}

# IP protocol numbers (K6, D-49): the word means the number.
IP_PROTOCOL = {"6": ["TCP"], "17": ["UDP"], "1": ["ICMP"], "58": ["ICMPv6"]}

# -- booleans: (leaf name, value) -> phrases ------------------------------------
BOOLEAN: dict[tuple[str, str], list[str]] = {
    ("enabled", "false"): ["administratively disable", "shut down"],
    ("forwarding", "true"): ["enable IPv4 forwarding"],
    ("create-global-addresses", "false"): ["disable stateless global address autoconfiguration"],
    ("send-advertisements", "true"): ["send router advertisements"],
    ("managed-flag", "true"): ["Managed (M) flag", "Managed flag"],
    ("other-config-flag", "true"): ["Other configuration (O) flag", "Other configuration flag"],
    ("enable", "true"): ["enable the NAT instance"],
    ("iburst", "true"): ["iburst"],
    ("prefer", "true"): ["prefer"],
    ("enable-ingress-filtering", "true"): ["ingress filtering"],
    ("gate-enabled", "true"): [
        "enable the gate control",
        "gate control enabled",
        "enable gate control",
    ],
}

# -- term list (D-56, docs/verbalizacio-tervezet.md 6) ---------------------------
ALLOWED_SINGLE = """
name type index id code address port server instance policy protocol interface route system
routing bridge component search location contact enable enabled timeout attempts options actions
priority prefix pool subnet timers clock authentication ingress egress forwarding
ipv4 ipv6 mtu neighbor acl tcp udp icmp ethertype nat hostname ntp iburst prefer dns radius
vlan vid pvid tagged untagged gate seconds nanoseconds
""".split()
ALLOWED_PHRASES = (
    "next hop",
    "destination prefix",
    "outgoing interface",
    "prefix length",
    "router advertisements",
    "managed flag",
    "valid lifetime",
    "preferred lifetime",
    "source port",
    "destination port",
    "source mac address",
    "destination mac address",
    "lower port",
    "upper port",
    "udp timeout",
    "tcp idle timeout",
    "icmp timeout",
    "low threshold",
    "high threshold",
    "shared secret",
    "authentication port",
    "default priority",
    "priority regeneration",
    "traffic class",
    "aging time",
    "acceptable frame",
    "gate enabled",
    "base time",
)

# User decision V7 (D-58, approved 2026-11-29): common English words / network acronyms that are
# also single-word node names. Not part of the approved list until decided.
V7_CANDIDATES = (
    "active algorithm capabilities description external flags identification length "
    "lifetime limit logging offset operator password size speed state status total "
    "user version netmask ttl dscp pcp dei rib statistics origin machine platform "
    "reserved ip"
).split()
V7_APPROVED = True  # user decision 2026-11-29 (D-58)
# Words never treated as module identifiers even though a module uses them as
# prefix (they are ordinary network words or allowed terms).
NOT_IDENTIFIERS = {"ieee", "acl", "nat", "eth", "if", "ip", "rt", "sys"}


def norm(text: str) -> str:
    return re.sub(r"[\s_-]+", " ", text.lower()).strip()


@functools.cache
def allowed_phrases() -> frozenset[str]:
    out = {norm(w) for w in ALLOWED_SINGLE} | {norm(p) for p in ALLOWED_PHRASES}
    if V7_APPROVED:
        out.update(V7_CANDIDATES)
    return frozenset(out)


@functools.cache
def node_names() -> frozenset[str]:
    """All data node names of the measured modules, normalized (3.3)."""
    from harness.exposure import schema

    repo = Path(__file__).resolve().parent.parent
    mods = [
        m.strip()
        for m in (repo / "yang" / "measured-modules.txt").read_text().splitlines()
        if m.strip() and not m.startswith("#")
    ]
    names: set[str] = set()

    def walk(s) -> None:  # noqa: ANN001
        for c in getattr(s, "i_children", []) or []:
            if c.keyword in ("container", "list", "leaf", "leaf-list"):
                names.add(norm(c.arg))
            if c.keyword in ("container", "list", "choice", "case"):
                walk(c)

    ctx = schema()
    for m in mods:
        mod = ctx.get_module(m)
        if mod is not None:
            walk(mod)
    return frozenset(names)


def plural_ok(term: str, allowed: frozenset[str]) -> bool:
    """A plural of an allowed term is allowed (interfaces, routes, servers)."""
    return term.endswith("s") and (term[:-1] in allowed or term[:-2] in allowed)


@functools.cache
def forbidden_terms() -> frozenset[str]:
    allowed = allowed_phrases()
    return frozenset(n for n in node_names() if n not in allowed and not plural_ok(n, allowed))


@functools.cache
def module_identifiers() -> frozenset[str]:
    """Module names, prefixes and namespace URIs (always forbidden, 3.3)."""
    from harness.exposure import schema

    out: set[str] = set()
    for (_name, _rev), mod in schema().modules.items():
        out.add(mod.arg)
        p = mod.search_one("prefix")
        if p is not None and p.arg not in NOT_IDENTIFIERS:
            out.add(p.arg)
        ns = mod.search_one("namespace")
        if ns is not None:
            out.add(ns.arg)
    return frozenset(out)
