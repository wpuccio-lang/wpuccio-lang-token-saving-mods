ScrollCraft.mount(document.body);
(function(){
'use strict';
var reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
var clamp=function(v){return v<0?0:v>1?1:v}, span=function(p,a,b){return clamp((p-a)/(b-a))}, ease=function(t){return t*t*(3-2*t)};

/* ---- the door ----
   P is the 3x4 camera matrix recovered from the closed photograph (door width = 1,
   hinge at the origin), in the 1440px square the chest layers share. */
var P=[1101.3733,195.82328,444.77607,1334.90663,16.61713,1243.09254,246.35774,723.88149,0.05811113,0.35905436,0.93150581,1.43074243],H=0.71,TW=1000,TH=606,END=103*Math.PI/180;
var act=document.getElementById('chest'),chest=act.querySelector('[data-door]'),front=chest.querySelector('.door--front'),back=chest.querySelector('.door--back'),
    closed=chest.querySelector('.chest__closed'),open=chest.querySelector('.chest__open'),swing=chest.querySelector('.chest__swing'),words=act.querySelector('.secret__words');
function proj(x,y,z,k){var w=P[8]*x+P[9]*y+P[10]*z+P[11];return[(P[0]*x+P[1]*y+P[2]*z+P[3])/w*k,(P[4]*x+P[5]*y+P[6]*z+P[7])/w*k]}
/* projective map of the TW x TH texture onto a quad, as a CSS matrix3d */
function quad(q){
  var x0=q[0][0],y0=q[0][1],x1=q[1][0],y1=q[1][1],x2=q[2][0],y2=q[2][1],x3=q[3][0],y3=q[3][1],
      dx1=x1-x2,dx2=x3-x2,dy1=y1-y2,dy2=y3-y2,sx=x0-x1+x2-x3,sy=y0-y1+y2-y3,d=dx1*dy2-dx2*dy1,
      g=(sx*dy2-dx2*sy)/d,h=(dx1*sy-sx*dy1)/d;
  return'matrix3d('+[(x1-x0+g*x1)/TW,(y1-y0+g*y1)/TW,0,g/TW,(x3-x0+h*x3)/TH,(y3-y0+h*y3)/TH,0,h/TH,0,0,1,0,x0,y0,0,1].map(function(v){return v.toFixed(9)}).join(',')+')'}
function drawDoor(a){
  var k=chest.clientWidth/1440,c=-Math.cos(a),z=-Math.sin(a),
      ot=proj(c,0,z,k),ht=proj(0,0,0,k),hb=proj(0,H,0,k),ob=proj(c,H,z,k),
      facing=(ht[0]-ot[0])*(ob[1]-ot[1])-(ht[1]-ot[1])*(ob[0]-ot[0])>0;
  front.style.visibility=facing?'visible':'hidden';back.style.visibility=facing?'hidden':'visible';
  if(facing){front.style.transform=quad([ot,ht,hb,ob]);front.style.filter='brightness('+(1-.28*Math.sin(a)).toFixed(3)+')'}
  else{back.style.transform=quad([ht,ot,ob,hb]);back.style.filter='brightness('+(.72+.28*span(a,1.1,END)).toFixed(3)+')'}
}
var shown=-1,width=0;
function chestFrame(){
  var target=parseFloat(act.style.getPropertyValue('--sc-p'))||0;
  if(reduce)target=target>.45?1:0;
  var next=shown<0||reduce?target:shown+(target-shown)*.16;
  if(Math.abs(target-next)<.0004)next=target;
  if(next===shown&&width===chest.clientWidth)return;
  shown=next;width=chest.clientWidth;
  var t=ease(span(next,.2,.72)),land=ease(span(next,.72,.775));
  closed.style.opacity=t>0?0:1;
  if(t>0)drawDoor(t*END);else front.style.visibility=back.style.visibility='hidden';
  open.style.opacity=land;swing.style.opacity=land>=1?0:1;
  words.style.setProperty('--strike',span(next,.5,.66).toFixed(3));
  words.style.setProperty('--answer',ease(span(next,.66,.76)).toFixed(3));
  chest.setAttribute('data-sc-verify-state',[Math.round(t*60),Math.round(land*20)].join('/'));
}
(function loop(){chestFrame();requestAnimationFrame(loop)})();

/* ---- index: jumps to a piece, including pieces inside the sideways wall ---- */
var wall=document.getElementById('wall'),rail=wall.querySelector('.rail'),stage=wall.querySelector('[data-sc-stage]'),nav=document.querySelector('.index'),toggle=nav.querySelector('button'),
    links=[].slice.call(nav.querySelectorAll('a')),bar=document.querySelector('.bar');
function centre(el){return el.offsetLeft+el.offsetWidth/2}
function topOf(el){return el.getBoundingClientRect().top+scrollY}
function go(id,smooth){
  var el=document.getElementById(id);if(!el)return;
  var y=topOf(el),how=smooth&&!reduce?'smooth':'instant';
  if(rail.contains(el)){
    y=topOf(wall);
    if(reduce)stage.scrollTo({left:centre(el)-innerWidth/2,behavior:'instant'});
    else{var over=(rail.scrollWidth-innerWidth)*1.02;y+=clamp((centre(el)-innerWidth/2)/over)*(wall.offsetHeight-innerHeight)}
  }
  scrollTo({top:y+1,behavior:how});
}
function close(){nav.classList.remove('is-open');toggle.setAttribute('aria-expanded','false')}
document.addEventListener('click',function(e){
  var a=e.target.closest&&e.target.closest('a[href^="#"]');
  if(a){e.preventDefault();var id=a.hash.slice(1),skip=a.classList.contains('skip');go(id,!skip);if(skip)document.getElementById(id).focus({preventScroll:true});try{history.replaceState(null,'','#'+id)}catch(_){}close();return}
  if(!nav.contains(e.target))close();
});
toggle.addEventListener('click',function(){var on=nav.classList.toggle('is-open');toggle.setAttribute('aria-expanded',String(on))});
document.addEventListener('keydown',function(e){if(e.key==='Escape'&&nav.classList.contains('is-open')){close();toggle.focus()}});

var items=[].slice.call(rail.children),current='';
function mark(){
  var mid=innerHeight/2,id='';
  var r=wall.getBoundingClientRect(),c=act.getBoundingClientRect();
  if(r.top>mid)id='bowl';
  else if(r.bottom>mid){var best=1e9;items.forEach(function(it){var b=it.getBoundingClientRect(),d=Math.abs(b.left+b.width/2-innerWidth/2);if(d<best){best=d;id=it.id}})}
  else if(c.bottom>mid)id='chest';
  if(id===current)return;current=id;
  links.forEach(function(a){if(a.hash==='#'+id)a.setAttribute('aria-current','true');else a.removeAttribute('aria-current')});
}
var queued=false;
addEventListener('scroll',function(){if(!queued){queued=true;requestAnimationFrame(function(){queued=false;mark()})}},{passive:true});
stage.addEventListener('scroll',mark,{passive:true});
mark();
if(location.hash.length>1)addEventListener('load',function(){go(location.hash.slice(1),false)});
})();
