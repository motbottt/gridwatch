"""Download, validate, normalize and publish an EIA-930 warehouse snapshot."""
from __future__ import annotations
import argparse, csv, hashlib, json, math, os, sqlite3, tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/"
DEFAULT = BASE + "EIA930_BALANCE_2026_Jan_Jun.csv"
REGIONS = {"MISO":"Midcontinent ISO","PJM":"PJM Interconnection","ERCO":"ERCOT",
           "CISO":"California ISO","NYIS":"New York ISO","ISNE":"ISO New England",
           "SWPP":"Southwest Power Pool"}
ADJ = " (Adjusted)"
FUEL = "Net Generation (MW) from "
COLUMNS = {
    "demand": "Demand (MW) (Adjusted)", "forecast": "Demand Forecast (MW)",
    "generation": "Net Generation (MW) (Adjusted)", "interchange": "Total Interchange (MW) (Adjusted)",
    "coal":FUEL+"Coal"+ADJ, "gas":FUEL+"Natural Gas"+ADJ, "nuclear":FUEL+"Nuclear"+ADJ,
    "hydro":FUEL+"Hydropower Excluding Pumped Storage"+ADJ,
    "geothermal":FUEL+"Geothermal"+ADJ,
    "solar1":FUEL+"Solar without Integrated Battery Storage"+ADJ,
    "solar2":FUEL+"Solar witho Integrated Battery Storage"+ADJ,
    "wind1":FUEL+"Wind without Integrated Battery Storage"+ADJ,
    "wind2":FUEL+"Wind with Integrated Battery Storage"+ADJ,
}
def value(s):
    """Preserve missing, signed generation; ignore non-finite numbers."""
    if s is None or not s.strip(): return None
    try: x=float(s.replace(",", ""))
    except ValueError: return None
    return x if math.isfinite(x) else None

def add(*values):
    return sum(v for v in values if v is not None) if any(v is not None for v in values) else None

def normalized(row):
    stamp=datetime.strptime(row["UTC Time at End of Hour"],"%m/%d/%Y %I:%M:%S %p")
    if stamp.minute or stamp.second: raise ValueError("Non-hourly timestamp")
    ba=row["Balancing Authority"].strip()
    region=row["Region"].strip()
    if not ba or not region: raise ValueError("Missing BA or region")
    v={k:value(row.get(c)) for k,c in COLUMNS.items()}
    raw=value(row.get("Demand (MW)"))
    flags=0
    # EIA adjusted demand corrects published anomalies; avoid zero/negative demand and
    # implausibly large forecasts when evaluating accuracy. Missing stays NULL.
    if v["demand"] is not None and not 0 < v["demand"] <= 500000:
        v["demand"]=None; flags|=1
    if v["forecast"] is not None and not 0 < v["forecast"] <= 500000:
        v["forecast"]=None; flags|=2
    if raw is not None and raw != v["demand"]: flags|=4
    return (ba,region,stamp.isoformat(timespec="seconds"),raw,v["demand"],v["forecast"],
            v["generation"],v["interchange"],v["coal"],v["gas"],v["nuclear"],v["hydro"],
            add(v["solar1"],v["solar2"]),add(v["wind1"],v["wind2"]),v["geothermal"],flags)

def fetch(source, cache):
    if not source.startswith("https://"): return Path(source)
    # Only fetch the public EIA host; do not accept arbitrary remote URLs.
    if not source.startswith(BASE): raise ValueError("Use an official EIA six-month CSV URL")
    cache.mkdir(parents=True,exist_ok=True)
    out=cache/source.rsplit("/",1)[1]
    with tempfile.NamedTemporaryFile(dir=cache,delete=False) as f:
        tmp=Path(f.name)
        try:
            with urlopen(Request(source,headers={"User-Agent":"GridWatch portfolio/1.0"}),timeout=90) as response:
                while block:=response.read(1048576): f.write(block)
            f.flush()
            os.replace(tmp,out)
        finally:
            tmp.unlink(missing_ok=True)
    return out

def sha256(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        while block:=f.read(1048576): h.update(block)
    return h.hexdigest()

def run(source=DEFAULT, database=ROOT/"warehouse/gridwatch.sqlite", output=ROOT/"docs/data/snapshot.json",
        cache=ROOT/"warehouse/cache", start="2026-01-02", end="2026-07-01", source_label=None):
    database, output, cache=map(Path,(database,output,cache))
    if datetime.fromisoformat(start)>=datetime.fromisoformat(end): raise ValueError("Invalid date interval")
    local=fetch(source,cache)
    database.parent.mkdir(parents=True,exist_ok=True);output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=database.parent,delete=False) as temp: tmp=Path(temp.name)
    db=sqlite3.connect(tmp)
    db.row_factory=sqlite3.Row
    try:
        db.executescript((ROOT/"sql/schema.sql").read_text())
        with local.open(encoding="utf-8-sig",newline="") as f:
            reader=csv.DictReader(f)
            required={"Balancing Authority","Region","UTC Time at End of Hour","Demand (MW)",*COLUMNS.values()}
            if missing:=required-set(reader.fieldnames or []): raise ValueError(f"Source schema changed: {missing}")
            batch=[];count=0
            for row in reader:
                batch.append(normalized(row));count+=1
                if len(batch)>=5000:
                    db.executemany("INSERT INTO fact_hourly VALUES ("+",".join("?"*16)+")",batch);batch=[]
            if batch: db.executemany("INSERT INTO fact_hourly VALUES ("+",".join("?"*16)+")",batch)
        if not count: raise ValueError("Empty source file")
        db.executescript((ROOT/"sql/marts.sql").read_text())
        stats=dict(db.execute("""SELECT count(*) AS rows,count(DISTINCT ba) AS authorities,
              count(DISTINCT region) AS regions,min(hour_utc) AS first_utc,max(hour_utc) AS last_utc,
              sum(demand_mw IS NULL) AS missing_demand,sum(forecast_mw IS NULL) AS missing_forecast,
              sum((flags&4)>0) AS adjusted_demand_rows FROM fact_hourly""").fetchone())
        if stats["rows"]!=count: raise AssertionError("Row count mismatch")
        digest=sha256(local)
        meta={"source":source_label or source,"sha256":digest,"source_file":local.name,
              "generated_at_utc":datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "start_utc":start,"end_exclusive_utc":end,**stats}
        db.execute("INSERT INTO ingest_manifest VALUES (?,?,?,?,?)",(meta["source"],digest,count,meta["first_utc"],meta["last_utc"]))
        selected={}
        for ba,name in REGIONS.items():
            daily=[dict(r) for r in db.execute("SELECT * FROM mart_daily WHERE ba=? AND day>=? AND day<? ORDER BY day",(ba,start,end))]
            if daily: selected[ba]={"name":name,"days":daily}
        if not selected: raise ValueError("No dashboard data in interval")
        payload={"meta":meta,"authorities":selected}
        packed=json.dumps(payload,separators=(",",":"),allow_nan=False)
        with tempfile.NamedTemporaryFile(dir=output.parent,delete=False,mode="w",encoding="utf-8") as o:
            outtmp=Path(o.name);o.write(packed)
        db.commit();db.close()
        os.replace(tmp,database);os.replace(outtmp,output)
        return payload
    finally:
        db.close();tmp.unlink(missing_ok=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",default=DEFAULT);p.add_argument("--database",type=Path,default=ROOT/"warehouse/gridwatch.sqlite")
    p.add_argument("--output",type=Path,default=ROOT/"docs/data/snapshot.json");p.add_argument("--cache",type=Path,default=ROOT/"warehouse/cache")
    p.add_argument("--start",default="2026-01-02");p.add_argument("--end",default="2026-07-01");p.add_argument("--source-label")
    args=p.parse_args(); result=run(**vars(args));print(json.dumps(result["meta"],indent=2))
if __name__=="__main__": main()
