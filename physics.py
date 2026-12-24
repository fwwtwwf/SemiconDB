from math import exp, sqrt, log

KB = 8.617333262145e-5
Q = 1.602176634e-19
VT = 300 * KB


def intrinsic(m):
    return sqrt(m["Nc_cm3"] * m["Nv_cm3"]) * exp(-m["Eg_eV"] / (2 * VT))


def mobility(fit, density, temperature=300):
    ratio = 300 / temperature
    maximum = fit["mu_max"] * ratio ** fit["t1"]
    ref = fit["nref_cm3"] * ratio ** fit["t2"]
    return fit["mu_min"] + (maximum - fit["mu_min"]) / (
        1 + (density / ref) ** fit["exponent"]
    )


def equilibrium(m, level, density, fits):
    """Solve majority - ni²/majority = N/(1 + b*majority) by bisection."""
    donor = level["role"] == "D"
    if level["qualifier"] == "lower_bound":
        raise ValueError("Для энергии ионизации указана только нижняя граница.")
    limit = 1e16 if donor else 1e17
    if not 1e14 <= density <= limit:
        raise ValueError(f"Диапазон концентраций от 1e14 до {limit:g} см⁻³.")
    ni = intrinsic(m)
    dos = m["Nc_cm3"] if donor else m["Nv_cm3"]
    b = (2 if donor else 4) * exp(level["energy_meV"] / (1000 * VT)) / dos
    low, high = ni, ni + density
    for _ in range(70):
        majority = (low + high) / 2
        if majority - ni**2 / majority < density / (1 + b * majority):
            low = majority
        else:
            high = majority
    fraction = 1 / (1 + b * majority)
    minority = ni**2 / majority
    n, p = (majority, minority) if donor else (minority, majority)
    mu_n, mu_p = (mobility(fits[m["host"], c], density) for c in "eh")
    sigma = Q * (n * mu_n + p * mu_p)
    return dict(
        ionized_fraction=fraction,
        n_cm3=n,
        p_cm3=p,
        sigma_S_cm=sigma,
        rho_ohm_cm=1 / sigma,
    )


def inputs(db):
    hosts = {m["host"]: m for m in db.execute("SELECT * FROM material")}
    fits = {
        (f["host"], f["carrier"]): f for f in db.execute("SELECT * FROM mobility_fit")
    }
    return hosts, fits


def concentrations(steps):
    return (10.0 ** (14 + j / 50) for j in range(steps + 1))


def populate(db):
    hosts, fits = inputs(db)
    db.executemany(
        "INSERT INTO intrinsic_model VALUES (?,?)",
        ((h, intrinsic(m)) for h, m in hosts.items()),
    )

    def transport():
        for t in range(200, 401, 4):
            for (host, carrier), fit in fits.items():
                for N in concentrations(250):
                    mu = mobility(fit, N, t)
                    yield host, carrier, t, N, mu, KB * t * mu

    db.executemany("INSERT INTO transport_model VALUES (?,?,?,?,?,?)", transport())

    def ionization():
        for level in db.execute("SELECT * FROM level WHERE qualifier <> 'lower_bound'"):
            for N in concentrations(100 if level["role"] == "D" else 150):
                result = equilibrium(hosts[level["host"]], level, N, fits)
                yield level["id"], N, *result.values()

    db.executemany("INSERT INTO ionization_model VALUES (?,?,?,?,?,?,?)", ionization())


def contact_pair(db, acceptor, na, donor, nd):
    """Расчёт для структуры p-InGaAs/n-InP без учёта разрывов зон."""
    hosts, fits = inputs(db)

    def side(h, sym, role, N):
        row = db.execute(
            "SELECT * FROM level WHERE host=? AND symbol=? AND role=?", (h, sym, role)
        ).fetchone()
        if row is None:
            raise ValueError(f"Нет данных об уровне {role} для {sym} в {h}.")
        return equilibrium(hosts[h], row, N, fits)

    left = side("InGaAs", acceptor, "A", na)
    right = side("InP", donor, "D", nd)
    vbi = VT * log(left["p_cm3"] * right["n_cm3"] / intrinsic(hosts["InGaAs"]) ** 2)
    return {
        "T_K": 300,
        "p_InGaAs": dict(symbol=acceptor, NA_cm3=na, **left),
        "n_InP": dict(symbol=donor, ND_cm3=nd, **right),
        "Vbi_D16_V": vbi,
        "assumption": "Использована собственная концентрация InGaAs. Разрывы зон не учитываются.",
    }
