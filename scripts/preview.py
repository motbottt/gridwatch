"""Create a static, source-derived overview for the README. Not a UI screenshot."""
import json, html
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
d=json.loads((ROOT/'docs/data/snapshot.json').read_text());rows=d['authorities']['MISO']['days']
def total(k):
    v=[x[k] for x in rows if x[k] is not None]
    return sum(v) if v else None
def esc(x): return html.escape(str(x))
demand=total('demand_mwh')/1e6; peak=max(r['peak_mw'] for r in rows)/1000
renew=sum(total(k) or 0 for k in ['wind_mwh','solar_mwh','hydro_mwh','geothermal_mwh'])/total('generation_mwh')*100
wape=total('error_mwh')/total('scored_demand')*100
parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="795" viewBox="0 0 1200 795" role="img" aria-label="Static GridWatch MISO overview from EIA historical data">','<rect width="1200" height="795" rx="20" fill="#0b1926"/>']
def rect(x,y,w,h,fill='#142532',stroke='#263b49',r=10):
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}"/>')
def text(x,y,s,size=14,color='#e9f5fa',weight=400):
    parts.append(f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}">{esc(s)}</text>')
rect(30,24,40,40,'#66e2bd','#66e2bd');text(42,54,'ϟ',30,'#06251d',800)
text(83,41,'GRIDWATCH',18,weight=700);text(83,57,'ENERGY INTELLIGENCE',10,'#9eb4c6',700)
text(30,110,'U.S. ELECTRICITY  /  HISTORICAL ANALYSIS',12,'#66e2bd',700)
text(30,160,'Power in perspective.',45,weight=700)
text(30,190,'Midcontinent ISO (MISO)  •  180 complete UTC days  •  Jan 2 – Jun 30, 2026',15,'#9eb4c6')
for i,(title,val,note) in enumerate([('ELECTRICITY DEMAND',f'{demand:.2f} TWh','Adjusted hourly demand'),('PEAK DEMAND',f'{peak:.1f} GW','Highest hourly load'),('RENEWABLE OUTPUT SHARE',f'{renew:.1f}%','Reported renewable generation'),('DAY-AHEAD FORECAST WAPE',f'{wape:.1f}%','Valid scored hours')]):
    x=30+i*289;rect(x,215,273,110);text(x+14,241,title,11,'#9eb4c6',700);text(x+14,282,val,31,'#66e2bd',700);text(x+14,305,note,12,'#9eb4c6')
rect(30,345,1140,236);text(50,372,'01  /  LOAD PROFILE',11,'#66e2bd',700);text(50,398,'Daily electricity demand',23,weight=700)
values=[r['demand_mwh']/1000 for r in rows];lo=0;hi=max(values)*1.1
for i in range(4):
    v=hi*i/3;y=546-117*i/3;parts.append(f'<path d="M85 {y:.1f}H1140" stroke="#263b49"/>');text(48,y+4,f'{v:.0f}',10,'#9eb4c6')
points=' '.join(f'{85+i/(len(values)-1)*1055:.2f},{546-v/hi*117:.2f}' for i,v in enumerate(values))
parts.append(f'<polyline points="{points}" fill="none" stroke="#66e2bd" stroke-width="2.5"/>')
for ix in [0,45,90,135,179]:text(85+ix/179*1015,568,rows[ix]['day'][5:],11,'#9eb4c6')
rect(30,601,556,160);rect(604,601,566,160)
text(50,628,'02  /  GENERATION MIX',11,'#66e2bd',700);text(624,628,'03  /  FORECAST BASELINE',11,'#66e2bd',700)
fuels=[('Gas','gas_mwh','#f2c976'),('Coal','coal_mwh','#8494a4'),('Wind','wind_mwh','#66e2bd'),('Nuclear','nuclear_mwh','#b6a4f9'),('Solar','solar_mwh','#f8a85a'),('Hydro','hydro_mwh','#6ba9fd')]
fuel_values=[total(k) or 0 for _,k,_ in fuels];total_fuel=sum(fuel_values)
x=50
for (label,k,c),v in zip(fuels,fuel_values):
    width=516*v/total_fuel;rect(x,649,width,23,c,c,0);x+=width
for i,(label,k,c) in enumerate(fuels):
    x=50+(i%3)*175;y=701+(i//3)*30;rect(x,y-10,10,10,c,c,2);text(x+15,y,label,12,'#9eb4c6')
f=100*total('matched_error')/total('matched_demand');b=100*total('naive_error')/total('matched_demand')
for i,(name,num,c) in enumerate([('EIA day-ahead',f,'#66e2bd'),('Prior-day baseline',b,'#6ba9fd')]):
    y=656+i*44;text(624,y+15,name,12);rect(760,y,302,18,'#263b49','#263b49');rect(760,y,num/max(f,b)*302,18,c,c);text(1076,y+15,f'{num:.2f}%',14)
text(30,781,'Source-derived static overview · EIA Form 930 · Not a live grid monitor or UI screenshot',11,'#9eb4c6')
parts.append('</svg>');(ROOT/'docs/images/dashboard-overview.svg').write_text('\n'.join(parts))
