import csv
import json
import sys
import zipfile
from pathlib import Path

RAW = Path(__file__).resolve().parent / "data" / "raw"


def extract(wheel):
    RAW.mkdir(exist_ok=True, parents=True)
    with zipfile.ZipFile(wheel) as z:
        if not any(n.startswith("solcore-5.10.1.dist-info/") for n in z.namelist()):
            raise ValueError("Expected the Solcore 5.10.1 distribution")

        def read(name):
            return z.read("solcore/material_data/" + name).decode().splitlines()

        params = json.loads("\n".join(read("mobility_parameters.json")))
        assert params["InGaAs"][3]["x"] == 0.53
        with (RAW / "mobility.csv").open("w", newline="") as f:
            w = csv.writer(f)
            keys = ["muMin", "muMax", "Nref", "l", "t1", "t2"]
            w.writerow(["host", "carrier", *keys, "source"])
            for h in ["InGaAs", "InP", "GaAs", "InAs"]:
                for i, carrier in enumerate(["e", "h"], 1):
                    w.writerow([h, carrier, *(params[h][i][k] for k in keys), "SC_mu"])

        with (RAW / "spectra.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["host", "format", "coordinate", "a", "b", "source"])
            for h in ["InP", "GaAs"]:
                n, k = [read(f"{h}-Material/{p}.txt") for p in "nk"]
                for left, right in zip(n, k, strict=True):
                    x, a = left.split()
                    y, b = right.split()
                    if x != y:
                        raise ValueError("Mismatched wavelength axes")
                    w.writerow([h, "m_n_k", x, a, b, "SC_" + h])
            for h, code in [("InGaAs", "053"), ("InAs", "100")]:
                for line in read(f"InGaAs-Material/{code}_InGaAs.txt"):
                    w.writerow([h, "eV_eps1_eps2", *line.split(), "SC_" + h])


if __name__ == "__main__":
    extract(sys.argv[1])
