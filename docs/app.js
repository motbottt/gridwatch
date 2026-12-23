'use strict';
const el=id=>document.getElementById(id);
const n=(v,d=0)=>v==null?'—':Number(v).toLocaleString('en-US',{maximumFractionDigits:d,minimumFractionDigits:d});
const sum=(a,k)=>{let values=a.map(x=>x[k]).filter(x=>x!=null);return values.length?values.reduce((x,y)=>x+y,0):null};
const pct=(a,b)=>a!=null&&b>0?a/b*100:null;
const p=v=>v==null?'—':n(v,1)+'%';
const fuel=[['Natural gas','gas_mwh','#f2c976'],['Nuclear','nuclear_mwh','#b6a4f9'],['Coal','coal_mwh','#8494a4'],['Wind','wind_mwh','#64e2bd'],['Solar','solar_mwh','#f8a85a'],['Hydro','hydro_mwh','#6ba9fd'],['Geothermal','geothermal_mwh','#e9a6ce']];
let data, selection=[];
function metric(label,value,note){return `<div class="kpi"><span class="label">${label}</span><strong>${value}</strong><small>${note}</small></div>`}
function bar(label,value,max,color,suffix){let width=value==null||max<=0?0:Math.max(0,value/max*100);return `<div class="barrow"><span>${label}</span><div class="track"><div class="fill" style="width:${Math.min(width,100)}%;background:${color}"></div></div><strong>${value==null?'—':n(value,1)+suffix}</strong></div>`}
function drawLine(rows){
 const w=1000,h=255,l=65,r=25,t=15,b=38,vals=rows.map(x=>x.demand_mwh==null?null:x.demand_mwh/1000);
 const good=vals.filter(x=>x!=null);if(!good.length){el('demand').textContent='No demand data for this window.';return;}
 const hi=Math.max(...good)*1.10||1,lo=0;const x=i=>l+(i/(Math.max(rows.length-1,1)))*(w-l-r),y=v=>h-b-(v-lo)/(hi-lo)*(h-t-b);
 let grid='';for(let i=0;i<=4;i++){const v=hi*i/4;grid+=`<line class="grid" x1="${l}" y1="${y(v)}" x2="${w-r}" y2="${y(v)}"/><text x="${l-8}" y="${y(v)+4}" text-anchor="end">${n(v)}</text>`;}
 let path='',prev=false,points='';vals.forEach((v,i)=>{if(v==null){prev=false;return;}path+=(prev?' L':'M')+x(i)+' '+y(v);prev=true;points+=`<circle cx="${x(i)}" cy="${y(v)}" r="3" fill="#66e2bd" opacity=".65" tabindex="0"><title>${rows[i].day}: ${n(v,1)} GWh</title></circle>`;});
 const indexes=[...new Set([0,Math.floor((rows.length-1)/4),Math.floor((rows.length-1)/2),Math.floor((rows.length-1)*3/4),rows.length-1])];let dates=indexes.map(i=>`<text x="${x(i)}" y="${h-12}" text-anchor="${i===0?'start':i===rows.length-1?'end':'middle'}">${rows[i].day.slice(5)}</text>`).join('');
 el('demand').innerHTML=`<svg role="img" aria-label="Daily electricity demand time series" viewBox="0 0 ${w} ${h}">${grid}<path d="${path}" stroke="#66e2bd" stroke-width="2.5" fill="none"/>${points}${dates}</svg>`;
}
function render(){
 if(!data)return;
 const ba=el('ba').value,start=el('start').value,end=el('end').value;
 if(!start||!end||start>end){el('error').textContent='Choose a valid date range.';return;}
 el('error').textContent='';
 selection=data.authorities[ba].days.filter(d=>d.day>=start&&d.day<=end);
 const a=selection;if(!a.length){el('error').textContent='No observations in selected date window.';['kpis','demand','mix','forecast','rows'].forEach(id=>el(id).innerHTML='');return;}
 const demand=sum(a,'demand_mwh'),generation=sum(a,'generation_mwh'),scored=sum(a,'scored_hours'),matched=sum(a,'matched_hours');
 const renewableParts=['hydro_mwh','solar_mwh','wind_mwh','geothermal_mwh'].map(k=>sum(a,k)).filter(x=>x!=null);
 const renew=renewableParts.length?renewableParts.reduce((x,y)=>x+y,0):null;
 const peak=Math.max(...a.map(x=>x.peak_mw||0)),wape=pct(sum(a,'error_mwh'),sum(a,'scored_demand'));
 el('status').textContent=a.length+' UTC days · '+n(sum(a,'observed_hours'))+' observations';
 el('kpis').innerHTML=metric('Electricity demand',n(demand==null?null:demand/1e6,2)+' TWh',a.length+' days · '+n(sum(a,'demand_hours'))+' reported hours')+metric('Peak demand',n(peak/1000,1)+' GW','Maximum hourly adjusted demand')+metric('Renewable output share',p(pct(renew,generation)),'Wind, solar, hydro & geothermal')+metric('Day-ahead forecast WAPE',p(wape),n(scored)+' valid forecast hours');
 drawLine(a);
 const mix=fuel.map(([label,k,color])=>[label,sum(a,k)==null?null:sum(a,k)/1000,color]);
 const max=Math.max(0,...mix.map(x=>x[1]||0));
 el('mix').innerHTML=mix.map(([label,v,c])=>bar(label,v,max,c,'')).join('')+'<p class="note">GWh · selected reported fuel categories (not exhaustive)</p>';
 const actual=pct(sum(a,'matched_error'),sum(a,'matched_demand')),naive=pct(sum(a,'naive_error'),sum(a,'matched_demand'));
 el('forecast').innerHTML='<div class="forecast">'+bar('EIA day-ahead',actual,Math.max(actual||0,naive||0),'#66e2bd','%')+bar('Prior-day baseline',naive,Math.max(actual||0,naive||0),'#6ba9fd','%')+'</div><p class="note">'+n(matched)+' matched forecast/actual/baseline hours.</p>';
 el('rows').innerHTML=a.slice().sort((x,y)=>(y.large_error_hours-x.large_error_hours)||(y.day.localeCompare(x.day))).slice(0,8).map(x=>`<tr><td>${x.day}</td><td>${n(x.demand_mwh==null?null:x.demand_mwh/1000,1)}</td><td>${n(x.peak_mw)}</td><td>${p(pct(x.error_mwh,x.scored_demand))}</td><td>${n(x.large_error_hours)}</td><td>${n(x.scored_hours)}/${n(x.observed_hours)}</td></tr>`).join('');
}
function reset(){const days=data.authorities[el('ba').value].days;el('start').value=days[0].day;el('end').value=days.at(-1).day;render();}
async function init(){
 try{const response=await fetch('data/snapshot.json');if(!response.ok)throw Error(response.status);data=await response.json();
 const meta=data.meta;el('coverage').textContent=meta.start_utc+' — '+Object.values(data.authorities)[0].days.at(-1).day;
 el('provenance').textContent=n(meta.rows)+' source hourly records · '+meta.authorities+' balancing authorities · '+meta.regions+' regions · Seven selected authorities shown. Source SHA-256 '+meta.sha256.slice(0,16)+'…';
 for(const [key,ba] of Object.entries(data.authorities)){const opt=document.createElement('option');opt.value=key;opt.textContent=ba.name+' ('+key+')';el('ba').append(opt);}
 el('ba').value='MISO';reset();
 el('ba').addEventListener('change',reset);['start','end'].forEach(id=>el(id).addEventListener('change',render));el('reset').addEventListener('click',reset);
 el('csv').addEventListener('click',()=>{if(!selection.length)return;const keys=Object.keys(selection[0]);const body=[keys.join(','),...selection.map(r=>keys.map(k=>r[k]??'').join(','))].join('\n');const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([body],{type:'text/csv'}));a.download='gridwatch-'+el('ba').value+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)});
 }catch(e){el('error').textContent='Could not load the data snapshot. Run the local HTTP server described in the README.';console.error(e);}
}
init();
