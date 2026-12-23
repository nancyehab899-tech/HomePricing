const form=document.querySelector('#form'), status=document.querySelector('#status'), result=document.querySelector('#result');
const labels={area_sqft:'Living area (sq ft)',rooms:'Total rooms',bedrooms:'Bedrooms',bathrooms:'Bathrooms',
property_type:'Property type',year_built:'Year built (up to 2010)',valuation_year:'Valuation year (for age)',garage_cars:'Garage capacity',central_air:'Central air',
fireplaces:'Fireplaces',overall_quality:'Overall quality (1–10)'};
const ranges={area_sqft:[100,4000,1,1400],rooms:[1,30,1,6],bedrooms:[0,15,1,3],bathrooms:[0,10,.5,2],
year_built:[1870,2010,1,1990],valuation_year:[2006,2010,1,2010],garage_cars:[0,6,1,2],fireplaces:[0,5,1,1],overall_quality:[1,10,1,6]};
const types={'1Fam':'Single family','2fmCon':'Two-family conversion','Duplex':'Duplex','Twnhs':'Townhouse interior','TwnhsE':'Townhouse end'};
function addField(parent,key,options){
 const label=document.createElement('label');label.textContent=labels[key];
 const el=document.createElement(options?'select':'input');el.name=key;el.required=true;
 if(options){for(const [value,title] of options){const o=document.createElement('option');o.value=value;o.textContent=title;el.append(o);}}
 else{const [min,max,step,val]=ranges[key];el.type='number';el.min=min;el.max=max;el.step=step;el.value=val;}
 label.append(el);document.querySelector(parent).append(label);
}
for(const key of ['area_sqft','rooms','bedrooms','bathrooms','property_type','year_built','valuation_year'])
 addField('#details',key,key==='property_type'?Object.entries(types):null);
for(const key of ['garage_cars','central_air','fireplaces','overall_quality'])
 addField('#amenities',key,key==='central_air'?[['Y','Yes'],['N','No']]:null);
fetch('/metadata').then(r=>{if(!r.ok)throw Error('Metadata unavailable');return r.json();}).then(m=>{
 const select=form.elements.neighborhood;
 for(const n of m.neighborhoods){const o=document.createElement('option');o.value=n;o.textContent=n;select.append(o);}
}).catch(()=>{status.textContent='Unable to load neighborhoods. Refresh the page.';status.className='error';});
form.addEventListener('submit',async e=>{
 e.preventDefault();result.hidden=true;status.className='';status.textContent='Calculating estimate…';
 const button=document.querySelector('#submit');button.disabled=true;
 const data=Object.fromEntries(new FormData(form));
 for(const key of Object.keys(ranges))data[key]=Number(data[key]);
 try{
  const response=await fetch('/predict',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
  const p=await response.json();
  if(!response.ok){const d=p.detail;throw Error(Array.isArray(d)?d.map(x=>(labels[x.loc.at(-1)]||'Input')+': '+x.msg).join('; '):(d||'Invalid input'));}
  document.querySelector('#price').textContent=new Intl.NumberFormat('en-US',{style:'currency',currency:p.currency,maximumFractionDigits:0}).format(p.estimate)+' USD';
  document.querySelector('#meta').textContent='Area: '+data.area_sqft.toLocaleString('en-US')+' sq ft · Model '+p.model_version;
  const list=document.querySelector('#warnings');list.replaceChildren(...p.warnings.map(w=>{const li=document.createElement('li');li.textContent=w;return li;}));
  document.querySelector('#meta').textContent+=' · Age in '+p.valuation_year+' · Historical 2006–2010 prices';
  result.hidden=false;status.textContent='Estimate ready.';
 }catch(err){status.className='error';status.textContent=err.message;}
 finally{button.disabled=false;}
});
