const seed=[{id:"K-001",name:"Workstation-01",os:"Windows 11",status:"ONLINE"},{id:"K-002",name:"Studio-Mac",os:"macOS",status:"ONLINE"},{id:"K-003",name:"Lab-Node",os:"Ubuntu Linux",status:"OFFLINE"}];
let ds=JSON.parse(localStorage.getItem("kael.devices")||"null")||seed;let ev=JSON.parse(localStorage.getItem("kael.events")||"null")||["Dashboard session started","Device heartbeat received"];let count=8;const $=s=>document.querySelector(s);
function save(){localStorage.setItem("kael.devices",JSON.stringify(ds));localStorage.setItem("kael.events",JSON.stringify(ev))}
function safe(s){return String(s).replace(/</g,"&lt;").replace(/>/g,"&gt;")}
function card(d){return '<article class="card"><span class="pill '+(d.status==="OFFLINE"?"offline":"")+'">● '+d.status+'</span><h3>'+safe(d.name)+'</h3><p>'+safe(d.os)+' · '+d.id+'</p></article>'}
function render(){let on=ds.filter(d=>d.status==="ONLINE").length;$("#total").textContent=ds.length;$("#online").textContent=on;$("#actions").textContent=count;$("#fleet").innerHTML=ds.slice(0,3).map(card).join("");$("#all").innerHTML=ds.map(card).join("");$("#recent").innerHTML=ev.slice(0,5).map(x=>"<p>· "+safe(x)+"</p>").join("");$("#logs").innerHTML=ev.map(x=>"<p>· "+safe(x)+"</p>").join("")}
function log(s){ev.unshift(s+" · "+new Date().toLocaleTimeString());count++;save();render()}
function add(){let n=prompt("Name this demo device","Demo device");if(!n)return;ds.push({id:"K-"+Date.now().toString().slice(-5),name:n,os:"Demo OS",status:"ONLINE"});log("Demo device added: "+n)}
document.querySelectorAll("[data-view]").forEach(b=>b.onclick=()=>{document.querySelectorAll(".view").forEach(v=>v.classList.add("hidden"));$("#"+b.dataset.view).classList.remove("hidden");$("#heading").textContent=b.dataset.view.toUpperCase()});
$("#add").onclick=add;$("#add2").onclick=add;$("#search").oninput=()=>{$("#all").innerHTML=ds.filter(d=>d.name.toLowerCase().includes($("#search").value.toLowerCase())).map(card).join("")};
$("#clear").onclick=()=>{ev=[];save();render()};
$("#save").onclick=()=>{document.title=$("#workspace").value+" // WEB CONTROL";document.documentElement.style.setProperty("--mint",$("#accent").value);log("Settings saved")};
$("#reset").onclick=()=>{if(confirm("Reset demo data?")){ds=seed.slice();ev=[];count=0;save();render()}};
render();