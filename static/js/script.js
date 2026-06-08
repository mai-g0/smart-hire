/* SmartHire — Main JS */
(function(){
  /* Theme */
  const html=document.documentElement;
  const btn=document.getElementById('themeToggle');
  const icon=document.getElementById('themeIcon');
  const saved=localStorage.getItem('sh-theme')||'light';
  html.setAttribute('data-theme',saved);
  if(icon) icon.className=saved==='dark'?'fa-solid fa-sun':'fa-solid fa-moon';
  if(btn) btn.addEventListener('click',function(){
    const next=html.getAttribute('data-theme')==='dark'?'light':'dark';
    html.setAttribute('data-theme',next);
    localStorage.setItem('sh-theme',next);
    if(icon) icon.className=next==='dark'?'fa-solid fa-sun':'fa-solid fa-moon';
  });
})();

document.addEventListener('DOMContentLoaded',function(){
  /* Auto-dismiss alerts */
  document.querySelectorAll('.alert').forEach(function(el){
    setTimeout(function(){
      el.style.transition='opacity .4s,transform .4s';
      el.style.opacity='0';el.style.transform='translateX(40px)';
      setTimeout(function(){el.remove()},400);
    },5000);
  });
  /* Navbar shadow on scroll */
  var nav=document.querySelector('.navbar');
  if(nav) window.addEventListener('scroll',function(){
    nav.style.boxShadow=window.scrollY>8?'0 4px 20px rgba(42,60,35,.12)':'';
  },{passive:true});
  /* Fade-up observer */
  var obs=new IntersectionObserver(function(entries){
    entries.forEach(function(e){if(e.isIntersecting){e.target.style.animationPlayState='running';obs.unobserve(e.target);}});
  },{threshold:.1});
  document.querySelectorAll('.fade-up').forEach(function(el){el.style.animationPlayState='paused';obs.observe(el);});
  /* Count-up */
  document.querySelectorAll('.stat-card-num[data-count]').forEach(function(el){
    var target=parseFloat(el.dataset.count)||0;
    var start=performance.now();
    function step(now){
      var p=Math.min((now-start)/1200,1);
      var e=1-Math.pow(1-p,3);
      el.textContent=Number.isInteger(target)?Math.round(target*e):(target*e).toFixed(1);
      if(p<1) requestAnimationFrame(step);else el.textContent=target;
    }
    requestAnimationFrame(step);
  });
  /* Confirmation modals */
  document.querySelectorAll('[data-confirm]').forEach(function(btn){
    btn.addEventListener('click',function(e){
      e.preventDefault();
      var msg=btn.dataset.confirm||'Are you sure?';
      showConfirmModal(msg,function(){
        var form=btn.closest('form');
        if(form) form.submit();
        else window.location.href=btn.href;
      });
    });
  });
});

function showConfirmModal(msg,onConfirm){
  var backdrop=document.getElementById('confirmModal');
  if(!backdrop){
    backdrop=document.createElement('div');
    backdrop.id='confirmModal';backdrop.className='modal-backdrop';
    backdrop.innerHTML='<div class="modal"><h3>Confirm Action</h3><p id="confirmMsg"></p><div class="modal-actions"><button class="btn btn-ghost btn-sm" id="confirmCancel">Cancel</button><button class="btn btn-danger btn-sm" id="confirmOk">Confirm</button></div></div>';
    document.body.appendChild(backdrop);
  }
  document.getElementById('confirmMsg').textContent=msg;
  backdrop.classList.add('open');
  document.getElementById('confirmCancel').onclick=function(){backdrop.classList.remove('open')};
  document.getElementById('confirmOk').onclick=function(){backdrop.classList.remove('open');onConfirm();};
  backdrop.addEventListener('click',function(e){if(e.target===backdrop) backdrop.classList.remove('open');});
}
