import asyncio, os, json, hmac, hashlib, time
from urllib.parse import parse_qsl
from aiohttp import web
from aiogram import Bot, Dispatcher, Router
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from aiogram.filters import Command, CommandObject

# ===== НАСТРОЙКИ (задай в Railway → Variables) =====
TOKEN = os.environ["9003918789:AAFQCOXzx9MsHuUOXPWlEf047N8w2I6h-Sw"]
WEBAPP_URL = os.environ.get("WEBAPP_URL", "https://hambot-production.up.railway.app")
ADMIN_IDS = {x.strip() for x in os.environ.get("ADMIN_IDS", "").split(",") if x.strip()}
DB_PATH = os.path.join(os.environ.get("DATA_DIR", "."), "users.json")

bot = Bot(token=TOKEN)
dp = Dispatcher()
router = Router()
BOT_USERNAME = ""

# ===== БАЗА (JSON-файл; на Railway подключи Volume и задай DATA_DIR) =====
try:
    with open(DB_PATH, encoding="utf-8") as f:
        db = json.load(f)
except Exception:
    db = {}
dirty = False

def new_rec(name="Игрок"):
    return {"data": None, "name": name, "score": 0, "friends": 0, "refPassive": 0,
            "pending": 0, "refBy": None}

async def flush_loop():
    global dirty
    while True:
        await asyncio.sleep(10)
        if dirty:
            dirty = False
            tmp = DB_PATH + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(db, f, ensure_ascii=False)
            os.replace(tmp, DB_PATH)

def check_init(init_data):
    """Проверка подписи Telegram: без неё любой мог бы писать чужие сохранения."""
    try:
        d = dict(parse_qsl(init_data, keep_blank_values=True))
        h = d.pop("hash")
        s = "\n".join(f"{k}={v}" for k, v in sorted(d.items()))
        key = hmac.new(b"WebAppData", TOKEN.encode(), hashlib.sha256).digest()
        if not hmac.compare_digest(hmac.new(key, s.encode(), hashlib.sha256).hexdigest(), h):
            return None
        if time.time() - int(d.get("auth_date", 0)) > 86400 * 7:
            return None
        return json.loads(d["user"])
    except Exception:
        return None

HTML_PAGE = r"""
<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover">
<title>Pumpkin Mega</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>
@import url('https://fonts.googleapis.com/css2?family=Unbounded:wght@500;700;900&family=Manrope:wght@500;700;800&display=swap');
:root{--bg:#12061f;--panel:rgba(255,255,255,.07);--line:rgba(255,160,60,.28);--or:#ff9a1f;--or2:#ff5a1f;--vi:#8b3dff;--tx:#fff3e6;--mu:#b99cd6;--ok:#2fe0a0}
*{box-sizing:border-box;margin:0;padding:0;font-family:'Manrope',sans-serif;user-select:none;-webkit-tap-highlight-color:transparent;touch-action:manipulation}
body{background:radial-gradient(120% 70% at 50% 0%,#3a0f5e 0%,var(--bg) 60%);color:var(--tx);height:100dvh;overflow:hidden;display:flex;flex-direction:column;padding-top:env(safe-area-inset-top)}
h1,h2,.num{font-family:'Unbounded',sans-serif}
#fx{position:fixed;inset:0;pointer-events:none;overflow:hidden;z-index:0}
#fx span{position:absolute;top:-10%;opacity:.14;animation:drift linear infinite}
@keyframes drift{to{transform:translateY(120vh) rotate(360deg)}}
.header{position:relative;z-index:2;display:flex;gap:8px;padding:10px 12px}
.pill{flex:1;background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:8px 10px;backdrop-filter:blur(8px)}
.pill small{display:block;font-size:10px;color:var(--mu);font-weight:700}
.pill b{font-size:13px;font-weight:800;display:block;margin-top:2px;white-space:nowrap}
.screen{position:relative;z-index:1;flex:1;display:none;flex-direction:column;align-items:center;padding:8px 14px 16px;overflow-y:auto;gap:12px}
.screen.active{display:flex}
.balance{font-family:'Unbounded';font-size:42px;font-weight:900;margin-top:4px;background:linear-gradient(180deg,#ffe2a8,var(--or) 55%,var(--or2));-webkit-background-clip:text;color:transparent;filter:drop-shadow(0 0 14px rgba(255,140,0,.5))}
.sub{font-size:12px;color:var(--mu);margin-top:-8px}
.stage{position:relative;width:min(270px,70vw);aspect-ratio:1;display:grid;place-items:center;margin:4px 0}
.ring{position:absolute;inset:-6px;border-radius:50%;background:conic-gradient(from 0deg,var(--or),var(--vi),var(--or2),var(--or));animation:spin 4s linear infinite;filter:blur(16px);opacity:.75}
.frenzy .ring{animation-duration:.8s;opacity:1}
@keyframes spin{to{transform:rotate(360deg)}}
.pump{position:relative;z-index:2;width:90%;height:90%;border-radius:50%;background:radial-gradient(circle at 35% 30%,#4a1a78,#1b0a2e 70%);border:3px solid var(--or);display:grid;place-items:center;font-size:min(130px,32vw);box-shadow:inset 0 0 40px rgba(0,0,0,.8),0 0 30px rgba(255,120,0,.35);animation:breathe 3s ease-in-out infinite;cursor:pointer;touch-action:none}
.pump.hit{animation:none;transform:scale(.93) rotate(var(--r,0deg))}
@keyframes breathe{50%{transform:scale(1.03)}}
.fl{position:fixed;z-index:50;font-family:'Unbounded';font-weight:900;font-size:22px;color:#ffd27a;pointer-events:none;text-shadow:0 2px 8px #000;animation:up .9s ease-out forwards}
.fl.crit{color:#ff5a7a;font-size:30px}
@keyframes up{to{opacity:0;transform:translateY(-110px) scale(1.4)}}
.bars{width:100%;display:flex;flex-direction:column;gap:10px}
.row{display:flex;justify-content:space-between;font-size:12px;color:var(--mu);font-weight:700;margin-bottom:5px}
.bar{height:10px;background:rgba(0,0,0,.4);border:1px solid var(--line);border-radius:6px;overflow:hidden}
.bar i{display:block;height:100%;width:0;border-radius:6px;transition:width .25s}
#lvbar{background:linear-gradient(90deg,var(--vi),var(--or))}
#enbar{background:linear-gradient(90deg,#17c98f,#7dffd0)}
.card{width:100%;background:var(--panel);border:1px solid var(--line);border-radius:18px;padding:14px;backdrop-filter:blur(8px)}
.card h2{font-size:14px;margin-bottom:6px;color:var(--or)}
.card p{font-size:12px;color:var(--mu);line-height:1.4}
.btn{background:linear-gradient(180deg,var(--or),var(--or2));color:#1b0a00;font-weight:800;border:0;padding:12px;border-radius:12px;font-size:14px;width:100%;cursor:pointer;box-shadow:0 4px 0 #a33a00}
.btn:active{transform:translateY(3px);box-shadow:0 1px 0 #a33a00}
.btn:disabled{background:#3b2c4d;color:#8c7aa3;box-shadow:none}
.btn.sm{width:auto;padding:9px 12px;font-size:12px;white-space:nowrap}
.btn.green{background:linear-gradient(180deg,#2fe0a0,#12a877);box-shadow:0 4px 0 #0a6a4b;color:#032}
.btn.red{background:#e74c3c;box-shadow:none;color:#fff}
.item{width:100%;display:flex;align-items:center;gap:10px;background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:10px}
.item .em{font-size:32px;width:46px;text-align:center}
.item .in{flex:1;min-width:0}
.item h3{font-size:13px}
.item p{font-size:11px;color:var(--mu);margin-top:2px}
.tabs{display:flex;gap:6px;width:100%}
.tab{flex:1;padding:10px 4px;background:var(--panel);color:var(--mu);border:1px solid var(--line);border-radius:12px;font-weight:800;font-size:12px}
.tab.active{background:var(--or);color:#1b0a00}
.list{width:100%;display:none;flex-direction:column;gap:8px}.list.active{display:flex}
.wheelbox{position:relative;width:230px;height:230px;margin:10px auto}
.wheelbox .ptr{position:absolute;top:-16px;left:50%;transform:translateX(-50%);font-size:30px;z-index:3;filter:drop-shadow(0 2px 4px #000)}
#wheel{width:100%;height:100%;border-radius:50%;border:5px solid var(--or);box-shadow:0 0 30px rgba(255,140,0,.4);transition:transform 4.2s cubic-bezier(.12,.7,.1,1)}
.legend{display:flex;flex-wrap:wrap;gap:6px;justify-content:center}
.legend span{font-size:11px;font-weight:800;background:var(--panel);border-radius:8px;padding:4px 8px}
.nav{position:relative;z-index:5;display:flex;justify-content:space-around;margin:0 10px calc(10px + env(safe-area-inset-bottom));padding:8px 4px;background:rgba(30,10,50,.8);border:1px solid var(--line);border-radius:22px;backdrop-filter:blur(14px)}
.nv{flex:1;display:flex;flex-direction:column;align-items:center;font-size:10px;font-weight:800;color:var(--mu);gap:2px;padding:4px 0;border-radius:14px}
.nv span{font-size:21px}.nv.active{color:var(--or);background:rgba(255,154,31,.12)}
#toast{position:fixed;left:50%;top:70px;transform:translate(-50%,-30px);background:#2a0e47;border:1px solid var(--or);border-radius:14px;padding:10px 16px;font-weight:800;font-size:13px;z-index:99;opacity:0;transition:.3s;max-width:88vw;text-align:center}
#toast.show{opacity:1;transform:translate(-50%,0)}
#banner{position:fixed;top:60px;left:50%;transform:translateX(-50%);z-index:60;background:linear-gradient(90deg,var(--vi),var(--or2));padding:6px 16px;border-radius:20px;font-family:'Unbounded';font-size:12px;font-weight:900;display:none}
#gold{position:fixed;z-index:40;font-size:46px;display:none;animation:bob 1s ease-in-out infinite;filter:drop-shadow(0 0 12px gold)}
@keyframes bob{50%{transform:translateY(-10px) scale(1.12)}}
.top{display:flex;justify-content:space-between;font-size:13px;font-weight:700;padding:7px 0;border-bottom:1px solid var(--line)}
@media(prefers-reduced-motion:reduce){*{animation:none!important}}
</style>
</head>
<body>
<div id="fx"></div><div id="toast"></div><div id="banner">🔥 ТЫКВЕННЫЙ БУМ x5</div><div id="gold">🌟</div>

<div class="header">
  <div class="pill"><small id="lvname">Семечко</small><b>Ур. <span id="lv">1</span></b></div>
  <div class="pill"><small>Пассив</small><b>+<span id="ps">0</span>/с</b></div>
  <div class="pill"><small>За клик</small><b>+<span id="tp">1</span></b></div>
</div>

<div id="screen-mine" class="screen active">
  <div class="balance" id="bal">0</div><div class="sub">монет</div>
  <div class="stage" id="stage"><div class="ring"></div><div class="pump" id="pump">🎃</div></div>
  <div class="bars">
    <div><div class="row"><span>До следующего уровня</span><span id="lvtxt"></span></div><div class="bar"><i id="lvbar"></i></div></div>
    <div><div class="row"><span>⚡ Энергия</span><span id="entxt"></span></div><div class="bar"><i id="enbar"></i></div></div>
  </div>
</div>

<div id="screen-games" class="screen">
  <h2 style="font-size:18px">🎰 Колесо фортуны</h2>
  <p class="sub" style="margin:0">Одна попытка — 1 000 монет</p>
  <div class="wheelbox"><div class="ptr">🔻</div><div id="wheel"></div></div>
  <div class="legend" id="legend"></div>
  <button class="btn" id="spinbtn" onclick="spinWheel()">Крутить за 1 000 💰</button>
</div>

<div id="screen-tasks" class="screen">
  <div class="card" style="text-align:center">
    <h2>🎁 Ежедневный подарок</h2>
    <p id="streak"></p>
    <div style="font-size:54px;margin:8px 0" id="giftem">🎁</div>
    <button class="btn" id="dailybtn" onclick="openDaily()">Забрать</button>
    <p id="dailytimer" style="margin-top:8px"></p>
  </div>
  <div id="tasks" style="width:100%;display:flex;flex-direction:column;gap:8px"></div>
</div>

<div id="screen-shop" class="screen">
  <div class="tabs">
    <button class="tab active" onclick="shopTab('up',this)">Улучшения</button>
    <button class="tab" onclick="shopTab('farm',this)">Фермы</button>
    <button class="tab" onclick="shopTab('skin',this)">Тыквы</button>
  </div>
  <div id="shop-up" class="list active"></div>
  <div id="shop-farm" class="list"></div>
  <div id="shop-skin" class="list"></div>
</div>

<div id="screen-friends" class="screen">
  <div class="card"><h2>👥 Приглашай друзей</h2>
    <p style="margin-bottom:10px">За каждого друга: <b>+50 000 монет</b> и <b>+5 к пассиву</b> навсегда. Друг получит 10 000 монет на старте.</p>
    <button class="btn" onclick="invite()">Пригласить друга</button>
    <p style="margin-top:8px">Приглашено: <b id="fc">0</b></p></div>
  <div class="card"><h2>🏆 Топ игроков</h2><div id="top"><p>Загрузка…</p></div></div>
</div>

<div id="screen-admin" class="screen">
  <h2 style="font-size:16px">🔧 Админ-панель</h2>
  <button class="btn" onclick="adm('coins')">💰 +1 000 000 монет</button>
  <button class="btn" onclick="adm('skins')">👑 Открыть все тыквы</button>
  <button class="btn" onclick="adm('power')">⚡ +100 к силе клика</button>
  <button class="btn" onclick="adm('passive')">📈 +100 к пассиву</button>
  <button class="btn green" onclick="adm('energy')">🔋 Полная энергия</button>
  <button class="btn red" onclick="adm('reset')">🗑 Полный сброс</button>
</div>

<div class="nav">
  <div class="nv active" onclick="tab('mine',this)"><span>🎃</span>Тап</div>
  <div class="nv" onclick="tab('games',this)"><span>🎰</span>Колесо</div>
  <div class="nv" onclick="tab('tasks',this)"><span>📋</span>Задания</div>
  <div class="nv" onclick="tab('shop',this)"><span>🛒</span>Магазин</div>
  <div class="nv" onclick="tab('friends',this)"><span>👥</span>Друзья</div>
  <div class="nv" id="nv-admin" style="display:none" onclick="tab('admin',this)"><span>🔧</span>Админ</div>
</div>

<script>
const tg=Telegram.WebApp;tg.ready();tg.expand();
try{tg.setHeaderColor('#12061f');tg.setBackgroundColor('#12061f')}catch(e){}
const $=id=>document.getElementById(id);
const fmt=n=>{n=Math.floor(n);if(n<1e4)return n.toLocaleString('ru');for(const[s,v]of[['B',1e9],['M',1e6],['K',1e3]])if(n>=v)return(n/v).toFixed(n>=v*100?0:1).replace('.0','')+s};
const hap=t=>{try{tg.HapticFeedback.impactOccurred(t||'light')}catch(e){}};
let tT;function toast(m){const t=$('toast');t.innerText=m;t.classList.add('show');clearTimeout(tT);tT=setTimeout(()=>t.classList.remove('show'),2200)}

const SKINS=[{id:"default",name:"Обычная тыква",emoji:"🎃",price:0},{id:"rich",name:"Золотая тыква",emoji:"🤑",price:50000},{id:"ghost",name:"Тыква-призрак",emoji:"👻",price:250000},{id:"ninja",name:"Тыква-ниндзя",emoji:"🥷",price:500000},{id:"king",name:"Король тыкв",emoji:"👑",price:5000000},{id:"cyborg",name:"Кибер-тыква",emoji:"🤖",price:100000000}];
const FARMS=[{id:"card1",name:"Тыквенная ферма",emoji:"🌾",price:100000,income:5},{id:"card2",name:"Завод сока",emoji:"🏭",price:500000,income:50},{id:"card3",name:"Крипто-бахча",emoji:"🪙",price:2000000,income:300},{id:"card4",name:"Космическая тыква",emoji:"🚀",price:10000000,income:2000}];
const UPS=[{id:"power",name:"Турбо-клик",emoji:"🚀",d:"+1 к силе клика",base:500,m:1.75,max:300},{id:"energy",name:"Большой бак",emoji:"🔋",d:"+50 к макс. энергии",base:400,m:1.7,max:100},{id:"regen",name:"Быстрая зарядка",emoji:"⚡",d:"+1 энергии в секунду",base:1500,m:2.2,max:10},{id:"crit",name:"Меткий удар",emoji:"💥",d:"+1% шанс крита (x5)",base:2000,m:1.9,max:30}];
const TASKS=[{id:"t1",name:"Тапнуть 1000 раз",goal:1000,k:"totalTaps",r:10000},{id:"t2",name:"Тапнуть 20 000 раз",goal:20000,k:"totalTaps",r:150000},{id:"t3",name:"Купить 5 улучшений",goal:5,k:"upgradesBought",r:50000},{id:"t4",name:"Пригласить друга",goal:1,k:"friends",r:100000},{id:"t5",name:"Крутить колесо 5 раз",goal:5,k:"spins",r:25000},{id:"t6",name:"Достичь 5 уровня",goal:5,k:"level",r:200000}];
const TITLES=["Семечко","Росток","Тыковка","Фермер","Тыквенный барон","Король Хэллоуина","Легенда"];
const DEF={balance:0,totalEarned:0,level:1,taps:0,tapsRequired:100,friends:0,lastDaily:0,streak:0,inventory:["default"],equippedSkin:"default",lastLogin:0,farms:{},up:{power:0,energy:0,regen:0,crit:0},claimed:[],totalTaps:0,upgradesBought:0,spins:0,energy:100,refPassive:0,adminPower:0,adminPassive:0};
let S=JSON.parse(JSON.stringify(DEF)),isAdmin=false,botName='',frenzyUntil=0;

function merge(d){
  const o={...JSON.parse(JSON.stringify(DEF)),...d};
  o.up={...DEF.up,...(d.up||{})};
  if(!d.up&&d.tapPower)o.up.power=Math.max(0,d.tapPower-1);          // миграция старых сохранений
  if(d.cardsOwned&&!d.farms){o.farms={};d.cardsOwned.forEach(i=>o.farms[i]=1)}
  if(d.claimedTasks&&!d.claimed)o.claimed=[];
  return o;
}
const maxEn=()=>100+S.up.energy*50, regen=()=>1+S.up.regen, crit=()=>.03+S.up.crit*.01;
const tapVal=()=>1+S.up.power+S.adminPower;
const passive=()=>FARMS.reduce((a,f)=>a+(S.farms[f.id]||0)*f.income,0)+S.refPassive+S.adminPassive;
const gain=v=>{S.balance+=v;S.totalEarned+=v};

async function api(p,o={}){o.headers={'Content-Type':'application/json','X-Init':tg.initData||''};const r=await fetch(p,o);if(r.status==403)throw 'auth';return r.json()}

(async()=>{
  try{
    const r=await api('/api/load');isAdmin=r.admin;botName=r.bot;
    if(r.data)S=merge(r.data);
    if(r.bonus){gain(r.bonus);setTimeout(()=>toast('🎁 Бонус за приглашение: '+fmt(r.bonus)),600)}
  }catch(e){toast('Открой игру через бота в Telegram')}
  const now=Date.now();
  if(S.lastLogin){
    const sec=Math.min((now-S.lastLogin)/1000,10800);   // оффлайн максимум 3 часа
    if(sec>10){S.energy=Math.min(maxEn(),S.energy+sec*regen());
      if(passive()>0){const e=Math.floor(sec*passive());gain(e);setTimeout(()=>toast('💤 Пока тебя не было: +'+fmt(e)+' 💰'),900)}}
  }
  S.lastLogin=now;
  if(isAdmin)$('nv-admin').style.display='flex';
  buildFx();buildWheel();renderAll();spawnGold();
  setInterval(()=>{if(S.energy<maxEn())S.energy=Math.min(maxEn(),S.energy+regen());gain(passive());ui()},1000);
  setInterval(save,5000);setInterval(daily,1000);
})();

function save(){S.lastLogin=Date.now();api('/api/save',{method:'POST',body:JSON.stringify({data:S})}).catch(()=>{})}
document.addEventListener('visibilitychange',()=>{if(document.hidden)save()});

function ui(){
  $('bal').innerText=fmt(S.balance);$('lv').innerText=S.level;$('lvname').innerText=TITLES[Math.min(S.level-1,TITLES.length-1)];
  $('ps').innerText=fmt(passive());$('tp').innerText=fmt(tapVal());
  $('lvtxt').innerText=fmt(S.taps)+' / '+fmt(S.tapsRequired);$('lvbar').style.width=Math.min(100,S.taps/S.tapsRequired*100)+'%';
  $('entxt').innerText=Math.floor(S.energy)+' / '+maxEn();$('enbar').style.width=Math.min(100,S.energy/maxEn()*100)+'%';
  $('stage').classList.toggle('frenzy',Date.now()<frenzyUntil);
  $('banner').style.display=Date.now()<frenzyUntil?'block':'none';
  const sk=SKINS.find(s=>s.id===S.equippedSkin);
  $('pump').innerText=S.equippedSkin!=="default"&&sk?sk.emoji:["🎃","🔥","👻","🧙","🌟","👑"][Math.min(S.level-1,5)];
}
function renderAll(){ui();renderShop();renderTasks();daily();$('fc').innerText=S.friends}

// ===== ТАП =====
function tap(x,y){
  if(S.energy<1){toast('😴 Энергия кончилась — подожди или прокачай зарядку');return}
  const c=Math.random()<crit(),v=tapVal()*(Date.now()<frenzyUntil?5:1)*(c?5:1);
  gain(v);S.energy-=1;S.taps++;S.totalTaps++;
  if(S.taps>=S.tapsRequired){S.taps=0;S.level++;S.tapsRequired=Math.floor(S.tapsRequired*2.5);const b=S.level*5000;gain(b);toast('🎉 Уровень '+S.level+'! +'+fmt(b)+' 💰');hap('heavy');renderTasks()}
  const f=document.createElement('div');f.className='fl'+(c?' crit':'');f.innerText=(c?'💥 ':'+')+fmt(v);
  f.style.left=(x-20)+'px';f.style.top=(y-30)+'px';document.body.appendChild(f);setTimeout(()=>f.remove(),900);
  hap(c?'rigid':'light');ui();
}
$('pump').addEventListener('pointerdown',e=>{e.preventDefault();const p=$('pump');p.style.setProperty('--r',((e.offsetX/p.offsetWidth-.5)*8)+'deg');p.classList.add('hit');tap(e.clientX,e.clientY)});
['pointerup','pointerleave','pointercancel'].forEach(t=>$('pump').addEventListener(t,()=>$('pump').classList.remove('hit')));

// ===== ЗОЛОТАЯ ЗВЕЗДА (x5 на 10 сек) =====
function spawnGold(){
  setTimeout(()=>{
    const g=$('gold');
    if($('screen-mine').classList.contains('active')){
      g.style.left=(30+Math.random()*(innerWidth-110))+'px';g.style.top=(130+Math.random()*(innerHeight*.45))+'px';g.style.display='block';
      g.onpointerdown=()=>{g.style.display='none';frenzyUntil=Date.now()+10000;hap('heavy');toast('🔥 Тыквенный бум! x5 на 10 секунд');setTimeout(ui,10100)};
      setTimeout(()=>g.style.display='none',6000);
    }
    spawnGold();
  },40000+Math.random()*50000);
}

// ===== ВКЛАДКИ =====
function tab(id,el){
  document.querySelectorAll('.screen').forEach(s=>s.classList.remove('active'));
  document.querySelectorAll('.nv').forEach(n=>n.classList.remove('active'));
  $('screen-'+id).classList.add('active');el.classList.add('active');
  if(id==='friends')loadTop();if(id==='shop')renderShop();if(id==='tasks')renderTasks();
}

// ===== КОЛЕСО =====
const PR=[{v:0,w:36.5,c:'#4a3a5e'},{v:200,w:26,c:'#1e90ff'},{v:500,w:20,c:'#2ed573'},{v:1000,w:12,c:'#ffa502'},{v:5000,w:5,c:'#9b59b6'},{v:50000,w:.5,c:'#ff4757'}];
let rot=0,spinning=false;
function buildWheel(){
  $('wheel').style.background='conic-gradient('+PR.map((p,i)=>p.c+' '+i*60+'deg '+(i+1)*60+'deg').join(',')+')';
  $('legend').innerHTML=PR.map(p=>'<span style="border-left:4px solid '+p.c+'">'+(p.v?fmt(p.v):'пусто')+'</span>').join('');
}
function spinWheel(){
  if(spinning)return;if(S.balance<1000)return toast('❌ Нужно 1 000 монет');
  S.balance-=1000;S.spins++;spinning=true;$('spinbtn').disabled=true;ui();
  let r=Math.random()*PR.reduce((a,p)=>a+p.w,0),i=0;
  for(;i<PR.length-1;i++){if((r-=PR[i].w)<0)break}
  const a=i*60+30,delta=((-a-rot)%360+360)%360;
  rot+=1800+delta+(Math.random()*40-20);
  $('wheel').style.transform='rotate('+rot+'deg)';
  setTimeout(()=>{
    const p=PR[i].v;gain(p);spinning=false;$('spinbtn').disabled=false;
    toast(p?'🎉 Выигрыш: '+fmt(p)+' 💰':'😢 Пусто. Попробуй ещё');hap(p>=5000?'heavy':'light');
    renderAll();save();
  },4300);
}

// ===== ЗАДАНИЯ И ПОДАРОК =====
const D=864e5;
function daily(){
  const left=D-(Date.now()-S.lastDaily),b=$('dailybtn');
  $('streak').innerText='Серия: '+S.streak+' дн. — чем длиннее серия, тем больше подарок';
  if(left<=0){b.disabled=false;b.innerText='Забрать подарок';$('dailytimer').innerText='Подарок готов!'}
  else{b.disabled=true;b.innerText='Уже получен';const h=Math.floor(left/36e5),m=Math.floor(left%36e5/6e4),s=Math.floor(left%6e4/1e3);$('dailytimer').innerText='Следующий через '+h+'ч '+m+'м '+s+'с'}
}
function openDaily(){
  const now=Date.now();if(now-S.lastDaily<D)return;
  S.streak=(now-S.lastDaily<2*D)?S.streak+1:1;
  const r=Math.floor((1000+Math.random()*4000)*(1+Math.min(S.streak,14)*.3));
  gain(r);S.lastDaily=now;hap('heavy');toast('🎁 +'+fmt(r)+' 💰 (серия '+S.streak+')');renderAll();save();
}
function renderTasks(){
  $('tasks').innerHTML=TASKS.map(t=>{
    const cur=S[t.k]||0,done=cur>=t.goal,cl=S.claimed.includes(t.id);
    const b=cl?'<b style="color:var(--ok);font-size:12px">✅ Получено</b>':done?'<button class="btn sm" onclick="claim(\''+t.id+'\')">Забрать</button>':'<span style="font-size:11px;color:var(--mu)">'+fmt(Math.min(cur,t.goal))+' / '+fmt(t.goal)+'</span>';
    return '<div class="item"><div class="in"><h3>'+t.name+'</h3><p>Награда: '+fmt(t.r)+' 💰</p></div>'+b+'</div>';
  }).join('');
}
function claim(id){const t=TASKS.find(x=>x.id===id);if(t&&!S.claimed.includes(id)&&(S[t.k]||0)>=t.goal){S.claimed.push(id);gain(t.r);toast('✅ +'+fmt(t.r)+' 💰');hap('medium');renderAll();save()}}

// ===== МАГАЗИН =====
function shopTab(t,el){document.querySelectorAll('.tab').forEach(x=>x.classList.remove('active'));document.querySelectorAll('.list').forEach(x=>x.classList.remove('active'));el.classList.add('active');$('shop-'+t).classList.add('active')}
const upCost=u=>Math.floor(u.base*Math.pow(u.m,S.up[u.id])),farmCost=f=>Math.floor(f.price*Math.pow(1.5,S.farms[f.id]||0));
function renderShop(){
  $('shop-up').innerHTML=UPS.map(u=>{const l=S.up[u.id],mx=l>=u.max;
    return '<div class="item"><div class="em">'+u.emoji+'</div><div class="in"><h3>'+u.name+' · ур. '+l+'</h3><p>'+u.d+'</p></div>'+(mx?'<b style="font-size:12px">MAX</b>':'<button class="btn sm" onclick="buyUp(\''+u.id+'\')">'+fmt(upCost(u))+' 💰</button>')+'</div>'}).join('');
  $('shop-farm').innerHTML=FARMS.map(f=>{const n=S.farms[f.id]||0;
    return '<div class="item"><div class="em">'+f.emoji+'</div><div class="in"><h3>'+f.name+' ×'+n+'</h3><p>+'+fmt(f.income)+' 💰/сек за штуку</p></div><button class="btn sm" onclick="buyFarm(\''+f.id+'\')">'+fmt(farmCost(f))+' 💰</button></div>'}).join('');
  $('shop-skin').innerHTML=SKINS.map(s=>{const own=S.inventory.includes(s.id),eq=S.equippedSkin===s.id;
    const b=eq?'<button class="btn sm" disabled>Надета</button>':own?'<button class="btn sm green" onclick="equip(\''+s.id+'\')">Надеть</button>':'<button class="btn sm" onclick="buySkin(\''+s.id+'\')">'+fmt(s.price)+' 💰</button>';
    return '<div class="item"><div class="em">'+s.emoji+'</div><div class="in"><h3>'+s.name+'</h3><p>'+(own?'Куплена':'Не куплена')+'</p></div>'+b+'</div>'}).join('');
}
function spend(p){if(S.balance<p){toast('❌ Не хватает монет');hap('rigid');return false}S.balance-=p;hap('medium');return true}
function buyUp(id){const u=UPS.find(x=>x.id===id);if(S.up[id]>=u.max||!spend(upCost(u)))return;S.up[id]++;S.upgradesBought++;renderAll();save()}
function buyFarm(id){const f=FARMS.find(x=>x.id===id);if(!spend(farmCost(f)))return;S.farms[id]=(S.farms[id]||0)+1;renderAll();save()}
function buySkin(id){const s=SKINS.find(x=>x.id===id);if(!spend(s.price))return;S.inventory.push(id);S.equippedSkin=id;renderAll();save()}
function equip(id){S.equippedSkin=id;renderAll();save()}

// ===== ДРУЗЬЯ =====
function invite(){
  if(!botName)return toast('Ссылка пока недоступна');
  const l='https://t.me/'+botName+'?start='+(tg.initDataUnsafe.user||{}).id;
  tg.openTelegramLink('https://t.me/share/url?url='+encodeURIComponent(l)+'&text='+encodeURIComponent('Залетай в Pumpkin Mega 🎃 — тапай тыкву и копи миллионы!'));
}
async function loadTop(){
  try{const r=await api('/api/top');$('top').innerHTML=r.map((u,i)=>'<div class="top"><span>'+(['🥇','🥈','🥉'][i]||(i+1)+'.')+' '+u.name.replace(/</g,'&lt;')+'</span><span>'+fmt(u.score)+'</span></div>').join('')||'<p>Пока никого нет</p>'}catch(e){$('top').innerHTML='<p>Не удалось загрузить</p>'}
  $('fc').innerText=S.friends;
}

// ===== АДМИНКА (доступ проверяет сервер по ADMIN_IDS) =====
function adm(a){
  if(!isAdmin)return;
  if(a==='coins')gain(1e6);
  if(a==='skins')SKINS.forEach(s=>{if(!S.inventory.includes(s.id))S.inventory.push(s.id)});
  if(a==='power')S.adminPower+=100;
  if(a==='passive')S.adminPassive+=100;
  if(a==='energy')S.energy=maxEn();
  if(a==='reset'){const k=S.lastLogin;S=JSON.parse(JSON.stringify(DEF));S.lastLogin=k}
  toast('✅ Готово');renderAll();save();
}

function buildFx(){const e=['🦇','👻','🕸️','🍬','🍂'];let h='';for(let i=0;i<9;i++)h+='<span style="left:'+Math.random()*95+'%;font-size:'+(16+Math.random()*20)+'px;animation-duration:'+(18+Math.random()*20)+'s;animation-delay:-'+Math.random()*30+'s">'+e[i%5]+'</span>';$('fx').innerHTML=h}
</script>
</body>
</html>
"""

# ===== API =====
async def handle_index(request):
    return web.Response(text=HTML_PAGE, content_type="text/html")

async def handle_load(request):
    global dirty
    u = check_init(request.headers.get("X-Init", ""))
    if not u:
        return web.json_response({"error": "auth"}, status=403)
    uid = str(u["id"])
    rec = db.setdefault(uid, new_rec())
    rec["name"] = u.get("first_name", "Игрок")
    d, bonus = rec["data"], 0
    if d is None:
        bonus, rec["pending"] = rec["pending"], 0
    else:
        d["balance"] = d.get("balance", 0) + rec["pending"]
        d["totalEarned"] = d.get("totalEarned", 0) + rec["pending"]
        rec["pending"] = 0
        d["friends"], d["refPassive"] = rec["friends"], rec["refPassive"]
    dirty = True
    return web.json_response({"data": d, "bonus": bonus, "admin": uid in ADMIN_IDS, "bot": BOT_USERNAME})

async def handle_save(request):
    global dirty
    u = check_init(request.headers.get("X-Init", ""))
    if not u:
        return web.json_response({"error": "auth"}, status=403)
    body = await request.json()
    d = body.get("data")
    if not isinstance(d, dict) or len(json.dumps(d)) > 20000:
        return web.json_response({"error": "bad data"}, status=400)
    rec = db.setdefault(str(u["id"]), new_rec())
    d["friends"], d["refPassive"] = rec["friends"], rec["refPassive"]  # рефералку считает только сервер
    rec["data"] = d
    rec["name"] = u.get("first_name", "Игрок")
    rec["score"] = d.get("totalEarned", 0) if isinstance(d.get("totalEarned"), (int, float)) else 0
    dirty = True
    return web.json_response({"status": "ok"})

async def handle_top(request):
    if not check_init(request.headers.get("X-Init", "")):
        return web.json_response({"error": "auth"}, status=403)
    best = sorted(db.values(), key=lambda r: r.get("score", 0), reverse=True)[:10]
    return web.json_response([{"name": r["name"], "score": r.get("score", 0)} for r in best if r.get("score", 0) > 0])

# ===== БОТ =====
@router.message(Command("start"))
async def cmd_start(message: Message, command: CommandObject):
    global dirty
    uid, arg = str(message.from_user.id), command.args
    if uid not in db:
        db[uid] = new_rec(message.from_user.first_name)
        if arg and arg.isdigit() and arg != uid and arg in db:
            db[uid]["refBy"] = arg
            db[uid]["pending"] = 10000
            inv = db[arg]
            inv["pending"] += 50000
            inv["refPassive"] += 5
            inv["friends"] += 1
            try:
                await bot.send_message(int(arg), f"👥 По твоей ссылке пришёл {message.from_user.first_name}!\n+50 000 💰 и +5 к пассиву")
            except Exception:
                pass
        dirty = True
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🎃 Играть", web_app=WebAppInfo(url=WEBAPP_URL))]])
    await message.answer("Добро пожаловать в Pumpkin Mega! 🎃\nТапай тыкву, лови золотые звёзды и копи миллионы.", reply_markup=kb)

async def main():
    global BOT_USERNAME
    BOT_USERNAME = (await bot.get_me()).username
    app = web.Application()
    app.router.add_get("/", handle_index)
    app.router.add_get("/api/load", handle_load)
    app.router.add_post("/api/save", handle_save)
    app.router.add_get("/api/top", handle_top)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    await web.TCPSite(runner, "0.0.0.0", port).start()
    asyncio.create_task(flush_loop())
    dp.include_router(router)
    print(f"Сервер запущен на порту {port}!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
