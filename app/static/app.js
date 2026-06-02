var API="/";
var currentSource=null;
var currentKeyword=null;
var articlesData=[];

//粒子系统
var canvas=document.getElementById("bg-canvas");
var ctx=canvas.getContext("2d");
var particles=[];
function resizeCanvas(){canvas.width=window.innerWidth;canvas.height=window.innerHeight}
window.addEventListener("resize",resizeCanvas);
resizeCanvas();

function Particle(){this.reset()}
Particle.prototype.reset=function(){
  this.x=Math.random()*canvas.width;
  this.y=Math.random()*canvas.height;
  this.size=Math.random()*2+0.5;
  this.speedX=(Math.random()-0.5)*0.3;
  this.speedY=(Math.random()-0.5)*0.3;
  this.opacity=Math.random()*0.5+0.1;
  this.color=Math.random()<0.3?"180,220,255":(Math.random()<0.5?"212,168,67":"80,200,120");
};
Particle.prototype.update=function(){
  this.x+=this.speedX;this.y+=this.speedY;
  if(this.x<0||this.x>canvas.width||this.y<0||this.y>canvas.height){this.reset()}
};
Particle.prototype.draw=function(){
  ctx.beginPath();ctx.arc(this.x,this.y,this.size,0,Math.PI*2);
  ctx.fillStyle="rgba("+this.color+","+this.opacity+")";ctx.fill();
};
for(var i=0;i<80;i++){particles.push(new Particle())}
function animateParticles(){
  ctx.clearRect(0,0,canvas.width,canvas.height);
  for(var i=0;i<particles.length;i++){particles[i].update();particles[i].draw()}
  requestAnimationFrame(animateParticles);
}
animateParticles();

//世界树
setTimeout(function(){
  var cx=canvas.width*0.85,cy=canvas.height*0.9;
  function branch(x,y,angle,depth,length){
    if(depth>8)return;
    var endX=x+Math.cos(angle)*length,endY=y-Math.sin(angle)*length;
    ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(endX,endY);
    ctx.strokeStyle="rgba(80,200,120,"+(0.05+depth*0.01)+")";
    ctx.lineWidth=Math.max(0.3,3-depth*0.4);ctx.stroke();
    if(Math.random()<0.6){
      ctx.beginPath();ctx.arc(endX,endY,1.5,0,Math.PI*2);
      ctx.fillStyle="rgba(212,168,67,"+(0.3+Math.random()*0.4)+")";ctx.fill();
    }
    branch(endX,endY,angle-0.4,depth+1,length*0.75);
    branch(endX,endY,angle+0.3,depth+1,length*0.7);
    branch(endX,endY,angle,depth+1,length*0.65);
  }
  branch(cx,cy,Math.PI/2,0,120);
},500);

//初始化统计卡片
function initStats(){document.getElementById("stats-row").innerHTML='<div class="glass-card stat-card"><div class="num" id="stat-total">0</div><div class="label">收录文章</div></div><div class="glass-card stat-card"><div class="num" id="stat-sources">0</div><div class="label">信息来源</div></div><div class="glass-card stat-card"><div class="num" id="stat-nodes">0</div><div class="label">知识节点</div></div><div class="glass-card stat-card"><div class="num" id="stat-hot">0</div><div class="label">热点追踪</div></div>'}
initStats();

var refreshBtn=null;

async function fetchStats(){
  try{
    var r=await fetch(API+"stats");
    var d=await r.json();
    document.getElementById("stat-total").textContent=d.total_articles||0;
    document.getElementById("stat-sources").textContent=Object.keys(d.by_source||{}).length;
    document.getElementById("stat-nodes").textContent=(d.graph_stats&&d.graph_stats.nodes)||0;
    document.getElementById("stat-hot").textContent=(d.hot_keywords||[]).length;
    renderKeywords(d.hot_keywords||[]);
    renderSourceStats(d.by_source||{});
  }catch(e){console.error(e)}
}

function renderKeywords(keywords){
  var c=document.getElementById("keyword-cloud");
  c.innerHTML=keywords.map(function(k){
    return '<span class="keyword-tag" onclick="filterByKeyword(this,\''+k.replace(/'/g,"\\'")+'\')">'+k+'</span>';
  }).join("");
}

function renderSourceStats(bySource){
  var c=document.getElementById("source-stats");
  var entries=Object.entries(bySource);
  var total=entries.reduce(function(a,b){return a+b[1]},0)||1;
  c.innerHTML=entries.map(function(e){
    return '<div><span>'+e[0]+'</span><span>'+e[1]+' ('+Math.round(e[1]/total*100)+'%)</span></div>';
  }).join("");
}

async function fetchArticles(silent){
  try{
    if(!silent){
      document.getElementById("article-list").innerHTML='<div class="loading">数据加载中...</div>';
    }
    var url=API+"articles?limit=50";
    if(currentSource)url+="&source="+currentSource;
    var r=await fetch(url);
    var d=await r.json();
    articlesData=d.articles||[];
    renderArticles(articlesData);
    renderSourceFilters(d);
    document.getElementById("update-time").textContent=new Date().toLocaleTimeString();
  }catch(e){
    console.error(e);
    if(!silent)document.getElementById("article-list").innerHTML='<div class="loading">加载失败，请重试</div>';
  }
}

function renderArticles(articles){
  var c=document.getElementById("article-list");
  var filtered=articles;
  if(currentKeyword){
    filtered=articles.filter(function(a){return a.title.indexOf(currentKeyword)!==-1});
  }
  if(filtered.length===0){
    c.innerHTML='<div class="loading">暂无相关信息</div>';
    return;
  }
  c.innerHTML=filtered.map(function(a){
    var isHot=a.triggered_by==="hotspot"||a.anomaly_score>0.7;
    var safeUrl=a.url.replace(/'/g,"\\'");
    return '<div class="glass-card article-card'+(isHot?" hotspot":"")+'" onclick="openArticle(\''+safeUrl+'\')"><h3>'+(isHot?"\u2726 ":"")+a.title+'</h3><div class="meta"><span>'+a.source+'</span>'+(a.author?"<span>"+a.author+"</span>":"")+'<span>'+(a.published_at?a.published_at.slice(0,10):"")+'</span></div><div class="score">重要性: '+(a.importance_score||0).toFixed(3)+' | 异常: '+(a.anomaly_score||0).toFixed(3)+'</div></div>';
  }).join("");
}

function renderSourceFilters(data){
  var c=document.getElementById("source-filter");
  var sources=[];
  if(data.articles){
    var seen={};
    data.articles.forEach(function(a){if(!seen[a.source]){seen[a.source]=true;sources.push(a.source)}});
  }
  var html='<span class="source-tag active" onclick="filterBySource(this,null)">全部</span>';
  sources.forEach(function(s){html+='<span class="source-tag" onclick="filterBySource(this,\''+s+'\')">'+s+'</span>'});
  c.innerHTML=html;
}

function filterBySource(el,source){
  currentSource=source;
  document.querySelectorAll(".source-tag").forEach(function(t){t.classList.remove("active")});
  el.classList.add("active");
  fetchArticles();
}

function filterByKeyword(el,keyword){
  if(currentKeyword===keyword){
    currentKeyword=null;
    el.classList.remove("active");
  }else{
    document.querySelectorAll(".keyword-tag").forEach(function(t){t.classList.remove("active")});
    el.classList.add("active");
    currentKeyword=keyword;
  }
  renderArticles(articlesData);
}

function openArticle(url){if(url)window.open(url,"_blank")}

//手动刷新，先抓取再更新列表
async function refreshAll(){
  var btn=document.querySelector(".toolbar button");
  if(!btn)return;
  btn.textContent="抓取中...";
  btn.disabled=true;
  try{
    var r=await fetch(API+"fetch",{method:"POST"});
    var result=await r.json();
    btn.textContent="分析中...";
    //等后端处理完
    await new Promise(function(resolve){setTimeout(resolve,3000)});
    await fetchStats();
    await fetchArticles(true);
  }catch(e){
    console.error(e);
    await fetchArticles(true);
  }
  btn.textContent="刷新数据";
  btn.disabled=false;
}

setInterval(function(){fetchStats();fetchArticles(true)},30000);
fetchStats();
fetchArticles();
