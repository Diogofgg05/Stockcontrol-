/* Native-select adapter of TERCIS PremiumSelect: original values and form semantics remain. */
(()=>{
"use strict";
if(!HTMLElement.prototype.showPopover)return;
let active=null,sequence=0;
const el=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n};
const normalize=s=>s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
const eligible=s=>s instanceof HTMLSelectElement&&!s.multiple&&s.size<=1&&!s.matches(":disabled")&&s.options.length>0&&!!s.closest("#app,dialog");
function close(restore=false){
 if(!active)return;
 const a=active;active=null;a.observer.disconnect();a.popup.hidePopover();a.popup.remove();a.select.removeAttribute("data-sc-select-open");
 if(a.oldExpanded===null)a.select.removeAttribute("aria-expanded");else a.select.setAttribute("aria-expanded",a.oldExpanded);
 if(a.oldControls===null)a.select.removeAttribute("aria-controls");else a.select.setAttribute("aria-controls",a.oldControls);
 if(restore&&a.select.isConnected&&!a.select.matches(":disabled"))a.select.focus({preventScroll:true});
}
function place(){
 const a=active;if(!a)return;
 if(!a.select.isConnected||a.select.matches(":disabled")||!a.select.getClientRects().length||a.select.closest("dialog:not([open])")){close();return}
 const r=a.select.getBoundingClientRect(),vw=document.documentElement.clientWidth,vh=window.innerHeight;
 if(r.bottom<0||r.top>vh||r.right<0||r.left>vw){close();return}
 const width=Math.min(Math.max(240,r.width),480,vw-24),below=vh-r.bottom-14,above=r.top-14,up=below<190&&above>below;
 const height=Math.min(340,Math.max(80,up?above:below));
 Object.assign(a.popup.style,{width:width+"px",maxHeight:height+"px",left:Math.max(12,Math.min(r.left,vw-width-12))+"px",top:up?"auto":Math.max(8,r.bottom+6)+"px",bottom:up?Math.max(8,vh-r.top+6)+"px":"auto"});
}
function isAvailable(o){return !o.disabled&&!o.hidden&&!(o.parentElement instanceof HTMLOptGroupElement&&(o.parentElement.disabled||o.parentElement.hidden))}
function highlight(index,scroll=true){
 const a=active;if(!a)return;const options=a.rows.filter(r=>r.getAttribute("aria-disabled")!=="true");
 a.current=options[index]||null;
 a.rows.forEach(r=>r.dataset.active=String(r===a.current));
 if(a.current){a.search.setAttribute("aria-activedescendant",a.current.id);if(scroll)a.current.scrollIntoView({block:"nearest"})}else a.search.removeAttribute("aria-activedescendant");
}
function choose(index,value){
 const a=active;if(!a)return;const s=a.select,o=s.options[index];
 if(!eligible(s)||!o||o.value!==value||!isAvailable(o))return;
 const changed=s.selectedIndex!==index;s.selectedIndex=index;close(true);
 if(changed){s.dispatchEvent(new Event("input",{bubbles:true}));s.dispatchEvent(new Event("change",{bubbles:true}))}
}
function render(){
 const a=active;if(!a)return;const s=a.select,query=normalize(a.search.value);a.list.replaceChildren();a.rows=[];let group=null;
 Array.from(s.options).forEach((o,index)=>{
  if(o.hidden||o.parentElement.hidden||!normalize(o.textContent+" "+o.value).includes(query))return;
  const g=o.parentElement instanceof HTMLOptGroupElement?o.parentElement.label:"";
  if(g!==group&&g){const h=el("div","sc-select-group",g);h.setAttribute("role","presentation");a.list.append(h)}group=g;
  const row=el("div","sc-select-option");row.id=a.list.id+"-"+index;row.setAttribute("role","option");row.setAttribute("aria-selected",String(index===s.selectedIndex));row.setAttribute("aria-disabled",String(!isAvailable(o)));
  const check=el("span","sc-select-check",index===s.selectedIndex?"✓":"");check.setAttribute("aria-hidden","true");row.append(check,el("span","",o.textContent.trim()||o.value));a.list.append(row);a.rows.push(row);
  row.addEventListener("pointermove",()=>{const i=a.rows.filter(r=>r.getAttribute("aria-disabled")!=="true").indexOf(row);if(i>=0)highlight(i,false)});
  row.addEventListener("mousedown",e=>e.preventDefault());
  row.addEventListener("click",()=>choose(index,o.value));
 });
 if(!a.rows.length)a.list.append(el("div","sc-select-empty","Nenhuma opção encontrada."));
 const enabled=a.rows.filter(r=>r.getAttribute("aria-disabled")!=="true");const i=enabled.findIndex(r=>r.getAttribute("aria-selected")==="true");highlight(Math.max(0,i),false);
}
function open(s,query=""){
 close();if(!eligible(s))return;
 const popup=el("div","sc-select-popup");popup.setAttribute("popover","manual");
 const searchBox=el("div","sc-select-search"),search=el("input");search.type="search";search.placeholder="Pesquisar opções…";search.autocomplete="off";search.setAttribute("role","combobox");search.setAttribute("aria-autocomplete","list");search.setAttribute("aria-expanded","true");
 const label=s.getAttribute("aria-label")||Array.from(s.labels||[]).map(l=>Array.from(l.childNodes).filter(n=>n.nodeType===3).map(n=>n.textContent).join(" ")).join(" ").trim()||"Selecionar opção";
 search.setAttribute("aria-label",label+" — pesquisar opções");
 const list=el("div","sc-select-options");list.id="sc-select-options-"+(++sequence);list.setAttribute("role","listbox");list.setAttribute("aria-label",label);search.setAttribute("aria-controls",list.id);
 searchBox.append(search);popup.append(searchBox,list,el("div","sc-select-help","↑ ↓ Navegar · Enter Selecionar · Esc Fechar"));
 (s.closest("dialog")||document.getElementById("app")).append(popup);
 const observer=new MutationObserver(()=>{if(active?.select===s){if(!eligible(s))close();else render()}});
 observer.observe(s,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:["disabled","hidden","value","label"]});
 active={select:s,popup,search,list,observer,rows:[],current:null,oldExpanded:s.getAttribute("aria-expanded"),oldControls:s.getAttribute("aria-controls")};
 s.dataset.scSelectOpen="true";s.setAttribute("aria-expanded","true");s.setAttribute("aria-controls",list.id);
 try{popup.showPopover()}catch{close();return}
 search.value=query;render();place();if(!active)return;search.focus({preventScroll:true});
 search.addEventListener("input",render);
 search.addEventListener("keydown",e=>{
  if(!active)return;const a=active,rows=a.rows.filter(r=>r.getAttribute("aria-disabled")!=="true"),i=rows.indexOf(a.current);
  if(e.key==="Escape"){e.preventDefault();e.stopPropagation();close(true)}
  else if(e.key==="Tab"){close(true)}
  else if(["ArrowDown","ArrowUp","Home","End"].includes(e.key)){e.preventDefault();highlight(e.key==="Home"?0:e.key==="End"?rows.length-1:e.key==="ArrowDown"?Math.min(rows.length-1,i+1):Math.max(0,i-1))}
  else if(e.key==="Enter"){e.preventDefault();if(a.current)a.current.click()}
 });
}
document.addEventListener("pointerdown",e=>{
 if(active&&!active.popup.contains(e.target)&&e.target!==active.select)close();
 if(e.button!==0||!eligible(e.target))return;
 e.preventDefault();if(active?.select===e.target)close(true);else open(e.target);
},true);
document.addEventListener("keydown",e=>{
 if(!eligible(e.target)||e.defaultPrevented||e.metaKey||e.ctrlKey)return;
 if(["ArrowDown","ArrowUp","Enter"," ","F4"].includes(e.key)){e.preventDefault();open(e.target)}
 else if(e.key.length===1&&!e.altKey){e.preventDefault();open(e.target,e.key)}
},true);
document.addEventListener("focusin",e=>{if(active&&!active.popup.contains(e.target)&&e.target!==active.select)close()});
document.addEventListener("scroll",e=>{if(active&&!active.popup.contains(e.target))place()},true);
window.addEventListener("resize",place);
document.addEventListener("close",e=>{if(active&&e.target.contains(active.select))close()},true);
new MutationObserver(()=>{if(active&&!active.select.isConnected)close()}).observe(document.body,{childList:true,subtree:true});
})();
