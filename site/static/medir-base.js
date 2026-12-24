(function(){try{
var L=localStorage,S=sessionStorage,N=navigator,q=new URLSearchParams(location.search);
if(q.has('eu')){var k=q.get('eu')==='0';L.setItem('qec_eu',k?'':'1');addEventListener('load',function(){alert(k?'As visitas deste navegador voltaram a ser contadas.':'Pronto: as visitas deste navegador não são mais contadas.')})}
if(location.hostname!=='matheusqec.com.br'||L.getItem('qec_eu')||N.webdriver||N.globalPrivacyControl)return;
var id=function(){var a=crypto.getRandomValues(new Uint8Array(10)),s='';for(var i=0;i<10;i++)s+=('0'+a[i].toString(16)).slice(-2);return s};
var u=L.getItem('qec_u');if(!u)L.setItem('qec_u',u=id());
var s=null;try{s=JSON.parse(S.getItem('qec_s'))}catch(e){}
var v=q.get('v')||'',r=document.referrer,h='';try{h=r?new URL(r).hostname:''}catch(e){}
if(!s||Date.now()-s.t>18e5||(v&&v!==s.y)){var o=/youtu/.test(h)||v?'youtube':/google|bing|duckduck|yahoo/.test(h)?'busca':/instagram|facebook|whatsapp|t\.co|tiktok|telegram|android-app/.test(h+r)?'social':h&&h!==location.hostname?'outro':'direto';s={s:id(),r:o,y:v,t:0}}
var guarda=function(){s.t=Date.now();try{S.setItem('qec_s',JSON.stringify(s))}catch(e){}};guarda();
var f=[];try{f=JSON.parse(S.getItem('qec_f'))||[];S.removeItem('qec_f')}catch(e){}
var manda=function(){if(!f.length)return;var n=Date.now(),e=f.splice(0,40).map(function(x){x.a=Math.round((n-x.a)/1e3);return x});
N.sendBeacon('https://qczctgrchaecrvzgdllz.supabase.co/functions/v1/coletar',JSON.stringify({u:u,s:s.s,r:s.r,y:s.y,e:e}))};
window.qec={ev:function(t,d,ja){d=d||{};d.t=t;d.a=Date.now();d.p=location.pathname;d.l=d.l||document.documentElement.className.split(' ')[0];d.n=s.n=(s.n||0)+1;f.push(d);guarda();if(ja)manda()},manda:manda,fica:function(){if(f.length)try{S.setItem('qec_f',JSON.stringify(f));f=[]}catch(e){manda()}}};
}catch(e){}})();
