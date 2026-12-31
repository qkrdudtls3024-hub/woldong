
(function(){
  var body=document.body;
  var range=document.getElementById('t-range');
  var out=document.getElementById('t-out');
  function fmt(t){var s=Math.abs(t).toFixed(1).replace(/\.0$/,'');return (t<0?'\u2212':'')+s+'\u00b0C';}
  function verdict(t,min){ if(t<=min-2) return ['danger','들이세요']; if(t<=min+2) return ['warn','경계 — 들일 준비']; return ['ok','베란다 OK']; }
  function apply(){
    if(!range) return;
    var t=parseFloat(range.value);
    if(out) out.textContent=fmt(t);
    body.setAttribute('data-t',t);
    var ok=0,warn=0,danger=0;
    var listD=document.getElementById('rows-danger'), listO=document.getElementById('rows-ok');
    var rows=document.querySelectorAll('#board .row');
    Array.prototype.forEach.call(rows,function(li){
      var min=parseFloat(li.getAttribute('data-min'));
      var v=verdict(t,min); var el=li.querySelector('[data-v]');
      if(el){el.className='verdict '+v[0]; el.textContent=v[1];}
      if(v[0]==='ok'){ ok++; if(listO && li.parentNode!==listO) listO.appendChild(li); }
      else { if(v[0]==='warn') warn++; else danger++; if(listD && li.parentNode!==listD) listD.appendChild(li); }
    });
    var cd=document.getElementById('cnt-danger'), co=document.getElementById('cnt-ok');
    if(cd) cd.textContent=(danger+warn); if(co) co.textContent=ok;
    var ed=document.getElementById('empty-danger'), eo=document.getElementById('empty-ok');
    if(ed) ed.hidden=(danger+warn)>0; if(eo) eo.hidden=ok>0;
    var f=document.getElementById('fig-ok'); if(f) f.textContent=ok;
    var n=document.getElementById('fig-note'); if(n) n.textContent='경계 '+warn+'종 · 들어야 함 '+danger+'종';
    var ft=document.getElementById('fig-t'); if(ft) ft.textContent=fmt(t);
  }
  if(range){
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
  // checklist (row & list checkboxes share one store)
  var KEY='woldong-list-v1';
  var store={};
  try{store=JSON.parse(localStorage.getItem(KEY)||'{}')||{}}catch(e){store={}}
  var boxes=document.querySelectorAll('.chk');
  function save(){try{localStorage.setItem(KEY,JSON.stringify(store))}catch(e){}}
  function count(){
    var n=0;
    document.querySelectorAll('.chk').forEach(function(b){ if(b.checked && b.closest('.chk-list')) n++; if(b.checked && b.closest('.row-add')) n=Math.max(n,0); });
    var ids={}; document.querySelectorAll('.chk:checked').forEach(function(b){ids[b.value]=1});
    var el=document.getElementById('chk-n'); if(el) el.textContent=Object.keys(ids).length;
  }
  boxes.forEach(function(b){
    b.checked=!!store[b.value];
    if(b.closest('li')) b.closest('li').classList.toggle('done',b.checked);
    b.addEventListener('change',function(){
      if(b.checked) store[b.value]=1; else delete store[b.value];
      document.querySelectorAll('.chk').forEach(function(o){
        if(o.value===b.value && o!==b){ o.checked=b.checked; if(o.closest('li')) o.closest('li').classList.toggle('done',b.checked); }
      });
      if(b.closest('li')) b.closest('li').classList.toggle('done',b.checked);
      save(); count();
    });
  });
  count();
  var pr=document.getElementById('chk-print'); if(pr) pr.addEventListener('click',function(){window.print();});
  // data status: 저장된 스냅샷 다시 읽기 (느림/실패/성공 상태를 화면에 보여 준다)
  var rb=document.getElementById('reload-btn'), ro=document.getElementById('reload-out');
  if(rb && ro){
    rb.addEventListener('click',function(){
      ro.className='reload-out'; ro.textContent='불러오는 중…';
      var slow=setTimeout(function(){ ro.className='reload-out slow'; ro.textContent='응답이 느립니다 — 저장된 스냅샷을 계속 보여 줍니다.'; }, 1500);
      var ctrl = window.AbortController ? new AbortController() : null;
      var to = ctrl ? setTimeout(function(){ ctrl.abort(); }, 6000) : null;
      fetch('data/snapshot.json', {cache:'no-store', signal: ctrl ? ctrl.signal : undefined})
        .then(function(r){ if(!r.ok) throw new Error('HTTP '+r.status); return r.json(); })
        .then(function(d){
          clearTimeout(slow); if(to) clearTimeout(to);
          if(!d || !d.week_start) throw new Error('empty');
          ro.className='reload-out'; ro.textContent='성공 — 측정 주 '+d.week_start+' (수집 '+d.fetched_at+') 저장본을 읽었습니다.';
        })
        .catch(function(e){
          clearTimeout(slow); if(to) clearTimeout(to);
          ro.className='reload-out err'; ro.textContent='불러오지 못했습니다('+e.message+') — 화면은 저장된 스냅샷을 계속 보여 줍니다.';
        });
    });
  }
})();
