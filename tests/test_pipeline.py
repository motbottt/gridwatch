import csv, json, sqlite3, tempfile, unittest
from pathlib import Path
from gridwatch.pipeline import COLUMNS, add, normalized, run, value

class PipelineTest(unittest.TestCase):
    def record(self,stamp="01/02/2026 1:00:00 AM", demand="1000",forecast="1100"):
        d={c:"" for c in COLUMNS.values()}
        d.update({"Balancing Authority":"MISO","Region":"MIDW","UTC Time at End of Hour":stamp,
                  "Demand (MW)":demand,COLUMNS["demand"]:demand,COLUMNS["forecast"]:forecast,
                  COLUMNS["generation"]:"1000",COLUMNS["wind1"]:"200",COLUMNS["solar1"]:"0"})
        return d
    def csv(self,path, rows):
        with path.open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    def test_missing_and_signed(self):
        self.assertIsNone(value(''));self.assertIsNone(value('NaN'));self.assertEqual(value('-15'),-15)
        self.assertIsNone(add(None,None));self.assertEqual(add(0,None),0)
    def test_reject_inexact_hour(self):
        with self.assertRaises(ValueError): normalized(self.record("01/02/2026 1:01:00 AM"))
    def test_invalid_forecast_is_null(self):
        self.assertIsNone(normalized(self.record(forecast="-12"))[5])
    def test_pipeline_exact_baseline_and_quality(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);source=p/'fixture.csv';db=p/'db.sqlite';out=p/'data.json'
            self.csv(source,[self.record("01/01/2026 1:00:00 AM","900","950"),self.record(),
                             self.record("01/02/2026 2:00:00 AM","2000","2500")])
            result=run(str(source),db,out,p/'cache')
            self.assertEqual(result['meta']['rows'],3)
            a=result['authorities']['MISO']['days'][0]
            self.assertEqual(a['demand_mwh'],3000);self.assertEqual(a['scored_hours'],2)
            self.assertEqual(a['matched_hours'],1);self.assertEqual(a['naive_error'],100)
            self.assertEqual(a['error_mwh'],600);self.assertEqual(a['large_error_hours'],1)
            self.assertEqual(a['wind_mwh'],400)
            self.assertEqual(json.loads(out.read_text()),result)
            with sqlite3.connect(db) as con:
                self.assertEqual(con.execute('PRAGMA integrity_check').fetchone()[0],'ok')
                self.assertEqual(con.execute('SELECT row_count FROM ingest_manifest').fetchone()[0],3)
            # A duplicate key cannot silently be accepted or overwrite the previous successful warehouse.
            self.csv(source,[self.record(),self.record()])
            with self.assertRaises(sqlite3.IntegrityError): run(str(source),db,out,p/'cache')
            self.assertEqual(json.loads(out.read_text())['meta']['rows'],3)
    def test_missing_source_schema(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);source=p/'bad.csv';source.write_text('foo\nbar\n')
            with self.assertRaises(ValueError): run(str(source),p/'db',p/'out',p/'cache')
if __name__=='__main__': unittest.main()
