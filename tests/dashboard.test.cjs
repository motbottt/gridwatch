// Exercise dashboard data and rendering logic without browser dependencies.
const assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm');
const snapshot=JSON.parse(fs.readFileSync('docs/data/snapshot.json','utf8'));
const elements=new Map();
function node(id){if(!elements.has(id))elements.set(id,{value:'',innerHTML:'',textContent:'',children:[],events:{},append(x){this.children.push(x)},addEventListener(k,fn){this.events[k]=fn},click(){this.clicked=true}});return elements.get(id)}
let downloaded;
const ctx={document:{getElementById:node,createElement(tag){return tag==='a'?{click(){downloaded=this.download}}:{};}},fetch:async()=>({ok:true,json:async()=>snapshot}),console,URL:{createObjectURL(){return 'blob:mock'},revokeObjectURL(){}},Blob:class{},setTimeout:()=>{}};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync('docs/app.js','utf8'),ctx);
setImmediate(()=>{
 assert.equal(node('ba').children.length,7);
 assert.match(node('status').textContent,/180 UTC days/);
 assert.equal((node('kpis').innerHTML.match(/class="kpi"/g)||[]).length,4);
 assert.match(node('demand').innerHTML,/<svg/);
 node('ba').value='PJM';node('ba').events.change();
 node('start').value='2026-06-01';node('end').value='2026-06-30';node('start').events.change();
 assert.match(node('status').textContent,/30 UTC days/);
 node('csv').events.click();assert.equal(downloaded,'gridwatch-PJM.csv');
 node('reset').events.click();assert.match(node('status').textContent,/180 UTC days/);
 node('start').value='2027-01-01';node('start').events.change();assert.match(node('error').textContent,/valid date range/);
 console.log('Dashboard logic passed: initial render, seven authorities, dates, KPI, SVG, download, reset and invalid date.');
});
