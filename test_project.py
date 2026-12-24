from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import closing
import math
import shutil
import sqlite3
import unittest

from database import build, connect, validate, DATA, DB, SQL, sql
from physics import inputs, equilibrium, contact_pair, mobility, VT


class ProjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = TemporaryDirectory()
        cls.folder = Path(cls.temp.name)
        cls.path = cls.folder / DB.name
        build(data=cls.folder)
        cls.db = connect(cls.path)
        cls.hosts, cls.fits = inputs(cls.db)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.temp.cleanup()

    def test_import(self):
        validate(self.db)
        expected = {
            "material": 4,
            "element": 11,
            "level": 34,
            "spectrum": 2965,
            "mobility_fit": 8,
            "transport_model": 102408,
            "ionization_model": 4182,
        }
        for name, count in expected.items():
            self.assertEqual(
                self.db.execute(f"SELECT count(*) FROM {name}").fetchone()[0], count
            )
        self.assertEqual(
            self.db.execute(
                "SELECT energy_meV FROM level WHERE host='InP' AND symbol='Zn'"
            ).fetchone()[0],
            35,
        )

    def test_queries(self):
        for path in SQL.glob("q_*.sql"):
            self.assertTrue(self.db.execute(sql(path.stem)).fetchall(), path.name)

    def test_readonly(self):
        self.assertEqual(self.db.execute("PRAGMA query_only").fetchone()[0], 1)
        with self.assertRaises(sqlite3.OperationalError):
            self.db.execute("CREATE TABLE probe(x)")

    def test_reject_invalid_values(self):
        with closing(connect(self.path, False)) as db:
            for stmt in [
                "INSERT INTO element VALUES ('')",
                "UPDATE level SET symbol='Xx'",
                "UPDATE level SET role='Z'",
                "UPDATE material SET Eg_eV=-1",
                "UPDATE material SET eps_r='bad'",
            ]:
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute(stmt)
                db.rollback()

    def test_failed_build_preserves_previous_database(self):
        bad = self.folder / "bad"
        shutil.copytree(DATA / "raw", bad)
        path = bad / "dopants.csv"
        path.write_text(
            path.read_text().replace("NSM_InGaAs_band", "missing_source", 1)
        )
        dest = self.folder / "dest"
        dest.mkdir()
        target = dest / DB.name
        shutil.copyfile(self.path, target)
        before = target.read_bytes()
        with self.assertRaises(sqlite3.IntegrityError):
            build(bad, dest)
        self.assertEqual(target.read_bytes(), before)

    def test_mass_action_neutrality_and_resistivity(self):
        for row in self.db.execute(
            "SELECT * FROM effects JOIN intrinsic_model USING(host)"
        ):
            n, p = row["n_cm3"], row["p_cm3"]
            net = (n - p) if row["role"] == "D" else (p - n)
            self.assertTrue(math.isclose(net, row["ionized_cm3"], rel_tol=1e-11))
            self.assertTrue(math.isclose(n * p, row["ni_calc_cm3"] ** 2, rel_tol=1e-12))
            self.assertAlmostEqual(row["rho_ohm_cm"] * row["sigma_S_cm"], 1.0)

    def test_bound_and_ranges(self):
        level = self.db.execute(
            "SELECT * FROM level WHERE qualifier='lower_bound'"
        ).fetchone()
        with self.assertRaises(ValueError):
            equilibrium(self.hosts["InAs"], level, 1e15, self.fits)
        with self.assertRaises(ValueError):
            contact_pair(self.db, "Zn", 1e20, "Si", 1e16)

    def test_transport(self):
        fit = self.fits["InP", "e"]
        self.assertAlmostEqual(mobility(fit, 3e17), 2800)
        self.assertEqual(
            self.db.execute(
                """
          SELECT count(*) FROM transport_model
          WHERE temperature_K=300 AND abs(D_classical_cm2_s/mu_cm2_Vs-?)>1e-12
        """,
                (VT,),
            ).fetchone()[0],
            0,
        )
        for f in self.fits.values():
            self.assertGreater(mobility(f, 1e15), mobility(f, 1e18))

    def test_species_and_contacts(self):
        a, b = [contact_pair(self.db, s, 1e17, "Si", 1e16) for s in ["Zn", "Mn"]]
        self.assertGreater(a["Vbi_D16_V"], b["Vbi_D16_V"])
        self.assertAlmostEqual(a["Vbi_D16_V"], 0.54541900437, places=9)
        self.assertAlmostEqual(
            b["p_InGaAs"]["rho_ohm_cm"] / a["p_InGaAs"]["rho_ohm_cm"],
            1.16190867,
            places=7,
        )

    def test_spectra(self):
        row = self.db.execute(
            "SELECT * FROM spectrum WHERE host='InP' ORDER BY wavelength_nm LIMIT 1"
        ).fetchone()
        self.assertAlmostEqual(row["wavelength_nm"], 207)
        self.assertAlmostEqual(row["optical_n"], 1.330201153)
        row = self.db.execute(
            "SELECT * FROM spectrum WHERE host='InGaAs' ORDER BY wavelength_nm LIMIT 1"
        ).fetchone()
        value = complex(row["optical_n"], row["optical_k"]) ** 2
        self.assertAlmostEqual(value.real, -3.3279)
        self.assertAlmostEqual(value.imag, 5.9415)


if __name__ == "__main__":
    unittest.main()
