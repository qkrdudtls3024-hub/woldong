
(function(){
  var body=document.body;
  var range=document.getElementById('t-range');
  var out=document.getElementById('t-out');
  if(range){
    function fmt(t){var s=Math.abs(t).toFixed(1).replace(/\.0$/,'');return (t<0?'\u2212':'')+s+'\u00b0C';}
    function verdict(t,min){ if(t<=min-2) return ['danger','들이세요']; if(t<=min+2) return ['warn','경계 — 들일 준비']; return ['ok','베란다 OK']; }
    function apply(){
      var t=parseFloat(range.value);
      if(out) out.textContent=fmt(t);
      body.setAttribute('data-t',t);
      var ok=0,warn=0,danger=0;
      document.querySelectorAll('#rows .row').forEach(function(li){
        var min=parseFloat(li.getAttribute('data-min'));
        var v=verdict(t,min); var el=li.querySelector('[data-v]');
        if(el){el.className='verdict '+v[0]; el.textContent=v[1];}
        var g=li.querySelector('.gauge'); if(g) g.setAttribute('class','gauge '+v[0]);
        if(v[0]==='ok') ok++; else if(v[0]==='warn') warn++; else danger++;
      });
      var f=document.getElementById('fig-ok'); if(f) f.textContent=ok;
      var n=document.getElementById('fig-note'); if(n) n.textContent='경계 '+warn+'종 · 들어야 함 '+danger+'종';
      var ft=document.getElementById('fig-t'); if(ft) ft.textContent=fmt(t);
    }
    range.addEventListener('input',apply);
    document.querySelectorAll('.preset').forEach(function(b){
      b.addEventListener('click',function(){
        var set=b.getAttribute('data-set');
        var base=parseFloat(range.getAttribute('data-default'));
        range.value = set==='default' ? base : (set==='plus4' ? base + 4 : 15);
        apply();
      });
    });
  }
  // checklist
  var KEY='woldong-list-v1';
  var store={};
  try{store=JSON.parse(localStorage.getItem(KEY)||'{}')||{}}catch(e){store={}}
  var boxes=document.querySelectorAll('.chk');
  function save(){try{localStorage.setItem(KEY,JSON.stringify(store))}catch(e){}}
  function count(){var n=0;boxes.forEach(function(b){if(b.checked)n++});var el=document.getElementById('chk-n');if(el)el.textContent=n;}
  boxes.forEach(function(b){
    var id=b.value;
    b.checked=!!store[id];
    if(b.closest('li')) b.closest('li').classList.toggle('done',b.checked);
    b.addEventListener('change',function(){
      if(b.checked)store[id]=1;else delete store[id];
      if(b.closest('li')) b.closest('li').classList.toggle('done',b.checked);
      save();count();
    });
  });
  count();
  var pr=document.getElementById('chk-print'); if(pr) pr.addEventListener('click',function(){window.print();});
})();
