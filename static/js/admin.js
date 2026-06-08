/* SmartHire Admin JS */
(function(){
  var html=document.documentElement;
  var saved=localStorage.getItem('sh-admin-theme')||'light';
  html.setAttribute('data-theme',saved);
  var btn=document.getElementById('adminThemeBtn');
  if(btn){
    btn.innerHTML=saved==='dark'?'<i class="fa-solid fa-sun"></i>':'<i class="fa-solid fa-moon"></i>';
    btn.addEventListener('click',function(){
      var next=html.getAttribute('data-theme')==='dark'?'light':'dark';
      html.setAttribute('data-theme',next);
      localStorage.setItem('sh-admin-theme',next);
      btn.innerHTML=next==='dark'?'<i class="fa-solid fa-sun"></i>':'<i class="fa-solid fa-moon"></i>';
    });
  }
})();

document.addEventListener('DOMContentLoaded',function(){
  /* Mobile sidebar */
  var sidebarToggle=document.getElementById('sidebarToggle');
  var sidebar=document.querySelector('.sidebar');
  if(sidebarToggle&&sidebar){
    sidebarToggle.addEventListener('click',function(){sidebar.classList.toggle('open')});
    document.addEventListener('click',function(e){
      if(!sidebar.contains(e.target)&&e.target!==sidebarToggle) sidebar.classList.remove('open');
    });
  }
  /* Active nav */
  var path=window.location.pathname;
  document.querySelectorAll('.nav-item').forEach(function(item){
    if(item.getAttribute('href')&&path.startsWith(item.getAttribute('href'))&&item.getAttribute('href')!=='/admin'){
      item.classList.add('active');
    }else if(item.getAttribute('href')==='/admin'&&(path==='/admin'||path==='/admin/')){
      item.classList.add('active');
    }
  });
  /* Confirm modals */
  document.querySelectorAll('[data-confirm]').forEach(function(el){
    el.addEventListener('click',function(e){
      e.preventDefault();
      showAdminConfirm(el.dataset.confirm||'Are you sure?',function(){
        var form=el.closest('form');
        if(form) form.submit();
        else window.location.href=el.href||el.dataset.href;
      });
    });
  });
  /* Auto-dismiss toasts */
  document.querySelectorAll('.toast').forEach(function(t){
    setTimeout(function(){t.style.opacity='0';setTimeout(function(){t.remove()},400)},4000);
  });
  /* Skeleton → real content */
  document.querySelectorAll('.a-skeleton[data-target]').forEach(function(sk){
    setTimeout(function(){
      var target=document.getElementById(sk.dataset.target);
      if(target){sk.style.display='none';target.style.display='';}
    },600);
  });
  /* Chart.js initialisation (if charts present) */
  initCharts();
});

function showAdminConfirm(msg,onConfirm){
  var bd=document.getElementById('adminConfirmModal');
  if(!bd){
    bd=document.createElement('div');bd.id='adminConfirmModal';bd.className='a-modal-backdrop';
    bd.innerHTML='<div class="a-modal"><h3>Confirm</h3><p id="adminConfirmMsg"></p><div class="a-modal-actions"><button class="a-btn a-btn-ghost a-btn-sm" id="adminConfirmCancel">Cancel</button><button class="a-btn a-btn-danger a-btn-sm" id="adminConfirmOk">Yes, proceed</button></div></div>';
    document.body.appendChild(bd);
  }
  document.getElementById('adminConfirmMsg').textContent=msg;
  bd.classList.add('open');
  document.getElementById('adminConfirmCancel').onclick=function(){bd.classList.remove('open')};
  document.getElementById('adminConfirmOk').onclick=function(){bd.classList.remove('open');onConfirm()};
  bd.addEventListener('click',function(e){if(e.target===bd)bd.classList.remove('open')});
}

function showToast(msg,type){
  type=type||'info';
  var container=document.querySelector('.toast-container');
  if(!container){container=document.createElement('div');container.className='toast-container';document.body.appendChild(container);}
  var icons={success:'fa-circle-check',error:'fa-circle-xmark',info:'fa-circle-info'};
  var t=document.createElement('div');t.className='toast toast-'+type;
  t.innerHTML='<i class="fa-solid '+( icons[type]||'fa-circle-info')+'"></i> '+msg;
  container.appendChild(t);
  setTimeout(function(){t.style.transition='opacity .4s';t.style.opacity='0';setTimeout(function(){t.remove()},400)},3800);
}

function initCharts(){
  if(typeof Chart==='undefined') return;
  Chart.defaults.font.family="'Plus Jakarta Sans',sans-serif";
  Chart.defaults.color='#8aaa92';

  var isDark=document.documentElement.getAttribute('data-theme')==='dark';
  var gridColor=isDark?'rgba(106,171,126,.08)':'rgba(74,124,89,.07)';
  var accentColor=isDark?'#6aab7e':'#4a7c59';
  var accentColor2=isDark?'#7dbcd6':'#2d7da8';

  /* Signups chart */
  var signupsEl=document.getElementById('signupsChart');
  if(signupsEl){
    var rawData=JSON.parse(signupsEl.dataset.values||'[]');
    new Chart(signupsEl,{
      type:'line',
      data:{
        labels:rawData.map(function(d){return d.date.slice(5)}),
        datasets:[{
          label:'Signups',data:rawData.map(function(d){return d.count}),
          borderColor:accentColor,backgroundColor:isDark?'rgba(106,171,126,.12)':'rgba(74,124,89,.1)',
          borderWidth:2,pointRadius:4,pointBackgroundColor:accentColor,fill:true,tension:.4
        }]
      },
      options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},
        scales:{x:{grid:{color:gridColor}},y:{grid:{color:gridColor},beginAtZero:true,ticks:{precision:0}}}}
    });
  }

  /* Revenue chart */
  var revenueEl=document.getElementById('revenueChart');
  if(revenueEl){
    var rawRev=JSON.parse(revenueEl.dataset.values||'[]');
    new Chart(revenueEl,{
      type:'bar',
      data:{
        labels:rawRev.map(function(d){return d.date.slice(5)}),
        datasets:[{
          label:'Revenue (KES)',data:rawRev.map(function(d){return d.amount}),
          backgroundColor:isDark?'rgba(125,188,214,.35)':'rgba(45,125,168,.2)',
          borderColor:accentColor2,borderWidth:1.5,borderRadius:5
        }]
      },
      options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},
        scales:{x:{grid:{color:gridColor}},y:{grid:{color:gridColor},beginAtZero:true}}}
    });
  }

  /* AI test status doughnut */
  var aiChartEl=document.getElementById('aiStatusChart');
  if(aiChartEl){
    var statsRaw=JSON.parse(aiChartEl.dataset.values||'[]');
    var labels=statsRaw.map(function(d){return d.status});
    var counts=statsRaw.map(function(d){return d.cnt});
    var colorMap={pass:'#3a7d5c',fail:'#8b3a2a',error:'#b07c2a'};
    new Chart(aiChartEl,{
      type:'doughnut',
      data:{labels:labels,datasets:[{data:counts,backgroundColor:labels.map(function(l){return colorMap[l]||'#aaa'}),borderWidth:0}]},
      options:{responsive:true,maintainAspectRatio:false,cutout:'68%',plugins:{legend:{position:'bottom'}}}
    });
  }
}
