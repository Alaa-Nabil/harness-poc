"""Sample data of section 8: the fictional Rivera household."""
A, B = "0700 555 0101", "0700 555 0102"


def _u(day, line, typ, zone, qty):
    return {"timestamp": f"{day}T12:00:00", "line": line, "type": typ, "zone": zone, "quantity": qty}


def sample_account():
    usage = [
        # Sam, August and September
        _u("2026-08-15", A, "data", "home", 6000), _u("2026-08-15", A, "voice", "home", 18000),
        _u("2026-08-15", A, "sms", "home", 90),
        _u("2026-09-15", A, "data", "home", 9000), _u("2026-09-15", A, "voice", "home", 21000),
        _u("2026-09-15", A, "sms", "home", 120),
    ]
    for day, zone, q in [("10-07", "home", 4800), ("10-14", "home", 5200), ("10-16", "zone1", 1200),
                         ("10-21", "home", 4900), ("10-28", "home", 5900), ("10-24", "zone2", 120),
                         ("10-25", "zone2", 130)]:
        usage.append(_u(f"2026-{day}", A, "data", zone, q))
    for day, zone, q in [("10-02", "home", 1830), ("10-05", "home", 2405), ("10-09", "home", 600),
                         ("10-12", "home", 3599), ("10-18", "home", 61), ("10-27", "home", 1200),
                         ("10-24", "zone2", 130), ("10-25", "zone2", 45)]:
        usage.append(_u(f"2026-{day}", A, "voice", zone, q))
    for day, zone, q in [("10-10", "home", 40), ("10-20", "home", 45), ("10-24", "zone2", 3)]:
        usage.append(_u(f"2026-{day}", A, "sms", zone, q))
    for day, q in [("11-03", 4096), ("11-08", 5120), ("11-12", 3072), ("11-18", 5120)]:
        usage.append(_u(f"2026-{day}", A, "data", "home", q))
    for day, q in [("11-02", 12000), ("11-06", 15000), ("11-10", 9000), ("11-14", 18000), ("11-19", 2955)]:
        usage.append(_u(f"2026-{day}", A, "voice", "home", q))
    usage.append(_u("2026-11-11", A, "sms", "home", 30))
    # Mia
    for month, (d, v, s) in {"08": (2000, 6000, 20), "09": (3000, 9000, 30), "10": (4000, 7200, 40)}.items():
        day = f"2026-{month}-15"
        usage += [_u(day, B, "data", "home", d), _u(day, B, "voice", "home", v), _u(day, B, "sms", "home", s)]
    usage += [_u("2026-11-10", B, "data", "home", 1500), _u("2026-11-10", B, "voice", "home", 3000),
              _u("2026-11-10", B, "sms", "home", 10)]
    return {
        "name": "Rivera household",
        "vat_rate": 20,
        "lines": [
            {"msisdn": A, "name": "Sam", "start_date": "2023-02-01", "addons": [],
             "plan_history": [{"plan": "start5", "from": "2023-02-01"}, {"plan": "plus20", "from": "2026-10-21"}]},
            {"msisdn": B, "name": "Mia", "start_date": "2025-09-01", "addons": [],
             "plan_history": [{"plan": "max", "from": "2025-09-01"}]},
        ],
        "usage": usage,
    }


def sample_payload():
    return {"account": sample_account(), "as_of": "2026-11-20", "selected_line": A, "currency": "€"}
