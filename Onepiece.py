from flask import Flask, request, render_template_string
import pandas as pd
import os

app = Flask(__name__)

# ──────────────────────────────────────────────
#  LOAD & CLEAN DATASET
# ──────────────────────────────────────────────
CSV_PATHS = [
    "anime.csv",
    os.path.join(os.path.expanduser("~"), "Downloads", "archive", "anime.csv"),
    os.path.join(os.path.expanduser("~"), "Downloads", "anime.csv"),
    r"C:\Users\Ramsai vakkapatla\Downloads\archive\anime.csv",
]

anime = None
for path in CSV_PATHS:
    if os.path.exists(path):
        anime = pd.read_csv(path)
        break

if anime is None:
    raise FileNotFoundError(
        "anime.csv not found. Place it in the same folder as this script "
        "or adjust CSV_PATHS above."
    )

# Normalise column names
anime.columns = anime.columns.str.strip().str.lower()

# Required columns
required = ['name', 'genre', 'rating']
anime = anime.dropna(subset=required)
anime['rating'] = pd.to_numeric(anime['rating'], errors='coerce')
anime = anime.dropna(subset=['rating'])
anime['rating'] = anime['rating'].round(2)

# Optional useful columns (keep if they exist)
optional_cols = ['type', 'episodes', 'members']
extra_cols = [c for c in optional_cols if c in anime.columns]

# Clean episodes
if 'episodes' in anime.columns:
    anime['episodes'] = anime['episodes'].replace('Unknown', '?')

# Clean members (format as 1.2M, 340K, etc.)
if 'members' in anime.columns:
    anime['members'] = pd.to_numeric(anime['members'], errors='coerce').fillna(0).astype(int)

# Build sorted genre list
all_genres = set()
for g in anime['genre'].dropna():
    for part in g.split(','):
        clean = part.strip()
        if clean:
            all_genres.add(clean)
GENRES = sorted(all_genres)

TYPES = sorted(anime['type'].dropna().unique().tolist()) if 'type' in anime.columns else []


# ──────────────────────────────────────────────
#  HOME PAGE
# ──────────────────────────────────────────────
HOME_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1.0"/>
<title>AniFind – Discover Anime</title>
<link href="https://fonts.googleapis.com/css2?family=Cinzel+Decorative:wght@700&family=Outfit:wght@300;400;600&display=swap" rel="stylesheet"/>
<style>
  *{margin:0;padding:0;box-sizing:border-box;}

  :root{
    --accent:#ff4757;
    --accent2:#ffa502;
    --glass:rgba(10,12,20,0.72);
    --border:rgba(255,255,255,0.10);
  }

  body{
    min-height:100vh;
    font-family:'Outfit',sans-serif;
    color:#fff;
    overflow-x:hidden;
    background:
      linear-gradient(rgba(0,0,0,0.55),rgba(0,0,0,0.65)),
      url('https://images4.alphacoders.com/135/thumb-1920-1352902.jpeg')
      center/cover no-repeat fixed;
  }

  /* ── animated grain overlay ── */
  body::before{
    content:'';
    position:fixed;inset:0;
    background-image:url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noise)' opacity='0.04'/%3E%3C/svg%3E");
    pointer-events:none;z-index:0;opacity:.5;
  }

  /* ── layout ── */
  .page{
    position:relative;z-index:1;
    min-height:100vh;
    display:flex;flex-direction:column;
    align-items:center;justify-content:center;
    padding:40px 20px;
  }

  /* ── logo/header ── */
  .logo{
    font-family:'Cinzel Decorative',serif;
    font-size:clamp(28px,5vw,52px);
    letter-spacing:2px;
    background:linear-gradient(135deg,#fff 30%,var(--accent2) 70%);
    -webkit-background-clip:text;-webkit-text-fill-color:transparent;
    margin-bottom:6px;
    animation:fadeDown .8s ease both;
  }
  .tagline{
    font-size:14px;letter-spacing:4px;text-transform:uppercase;
    color:rgba(255,255,255,.5);
    margin-bottom:44px;
    animation:fadeDown .9s .1s ease both;
  }

  /* ── card ── */
  .card{
    background:var(--glass);
    border:1px solid var(--border);
    backdrop-filter:blur(18px);
    border-radius:20px;
    padding:42px 48px;
    width:min(520px,100%);
    box-shadow:0 30px 80px rgba(0,0,0,.6),inset 0 1px 0 rgba(255,255,255,.08);
    animation:riseUp .7s .2s cubic-bezier(.22,1,.36,1) both;
  }

  .section-label{
    font-size:11px;letter-spacing:3px;text-transform:uppercase;
    color:var(--accent2);margin-bottom:8px;
  }

  /* ── form elements ── */
  .field{margin-bottom:22px;}

  select, input[type=text], input[type=number]{
    width:100%;
    padding:13px 16px;
    background:rgba(255,255,255,.06);
    border:1px solid var(--border);
    border-radius:10px;
    color:#fff;
    font-family:'Outfit',sans-serif;
    font-size:15px;
    outline:none;
    transition:border .2s,background .2s;
    appearance:none;
  }
  select option{background:#1a1f2e;color:#fff;}
  select:focus, input:focus{
    border-color:var(--accent);
    background:rgba(255,71,87,.07);
  }

  .row{display:flex;gap:14px;}
  .row .field{flex:1;}

  /* ── search bar ── */
  .search-wrap{position:relative;}
  .search-wrap input{padding-left:40px;}
  .search-wrap::before{
    content:'🔍';
    position:absolute;left:13px;top:50%;transform:translateY(-50%);
    font-size:14px;pointer-events:none;
  }

  /* ── range slider ── */
  input[type=range]{
    -webkit-appearance:none;
    width:100%;height:6px;
    background:linear-gradient(to right,var(--accent) 0%,var(--accent) var(--val,50%),rgba(255,255,255,.15) var(--val,50%));
    border-radius:4px;border:none;cursor:pointer;padding:0;
  }
  input[type=range]::-webkit-slider-thumb{
    -webkit-appearance:none;
    width:18px;height:18px;border-radius:50%;
    background:var(--accent);border:2px solid #fff;
    box-shadow:0 2px 8px rgba(0,0,0,.4);
  }
  .range-display{
    display:flex;justify-content:space-between;
    font-size:12px;color:rgba(255,255,255,.5);margin-top:6px;
  }
  #ratingVal{color:var(--accent2);font-weight:600;}

  /* ── divider ── */
  .divider{
    display:flex;align-items:center;gap:10px;
    margin:18px 0;color:rgba(255,255,255,.2);font-size:12px;
  }
  .divider::before,.divider::after{content:'';flex:1;height:1px;background:rgba(255,255,255,.1);}

  /* ── submit button ── */
  .btn{
    width:100%;padding:15px;
    background:linear-gradient(135deg,var(--accent),#c0392b);
    border:none;border-radius:10px;
    color:#fff;font-family:'Outfit',sans-serif;
    font-size:16px;font-weight:600;
    cursor:pointer;letter-spacing:.5px;
    box-shadow:0 4px 20px rgba(255,71,87,.35);
    transition:transform .15s,box-shadow .15s;
    position:relative;overflow:hidden;
  }
  .btn::after{
    content:'';position:absolute;inset:0;
    background:linear-gradient(135deg,rgba(255,255,255,.15),transparent);
  }
  .btn:hover{transform:translateY(-2px);box-shadow:0 8px 28px rgba(255,71,87,.5);}
  .btn:active{transform:translateY(0);}

  /* ── stats bar ── */
  .stats{
    margin-top:28px;
    display:flex;justify-content:center;gap:32px;
    animation:fadeUp .8s .5s ease both;
  }
  .stat{text-align:center;}
  .stat-num{font-size:22px;font-weight:700;color:var(--accent2);}
  .stat-lbl{font-size:11px;letter-spacing:2px;text-transform:uppercase;color:rgba(255,255,255,.4);}

  /* ── animations ── */
  @keyframes fadeDown{from{opacity:0;transform:translateY(-20px)}to{opacity:1;transform:none}}
  @keyframes riseUp{from{opacity:0;transform:translateY(30px)}to{opacity:1;transform:none}}
  @keyframes fadeUp{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
</style>
</head>
<body>
<div class="page">

  <div class="logo">🎌 AniFind</div>
  <div class="tagline">Discover Your Next Obsession</div>

  <div class="card">
    <form action="/recommend" method="POST">

      <!-- Search by name -->
      <div class="field">
        <div class="section-label">Search by Title</div>
        <div class="search-wrap">
          <input type="text" name="search" placeholder="e.g. Naruto, Attack on Titan…"/>
        </div>
      </div>

      <div class="divider">or filter by</div>

      <!-- Genre & Type -->
      <div class="row">
        <div class="field">
          <div class="section-label">Genre</div>
          <select name="genre">
            <option value="">All Genres</option>
            {% for g in genres %}
            <option>{{g}}</option>
            {% endfor %}
          </select>
        </div>
        {% if types %}
        <div class="field">
          <div class="section-label">Type</div>
          <select name="type">
            <option value="">All Types</option>
            {% for t in types %}
            <option>{{t}}</option>
            {% endfor %}
          </select>
        </div>
        {% endif %}
      </div>

      <!-- Min rating slider -->
      <div class="field">
        <div class="section-label">Min Rating — <span id="ratingVal">6.0</span></div>
        <input type="range" name="min_rating" id="ratingSlider"
               min="1" max="10" step="0.5" value="6"
               oninput="updateSlider(this)"/>
        <div class="range-display"><span>1</span><span>10</span></div>
      </div>

      <!-- Top N -->
      <div class="field">
        <div class="section-label">Results to Show</div>
        <select name="top_n">
          <option value="10">Top 10</option>
          <option value="20">Top 20</option>
          <option value="30">Top 30</option>
          <option value="50">Top 50</option>
        </select>
      </div>

      <button class="btn" type="submit">✦ Find Anime</button>
    </form>
  </div>

  <!-- Dataset stats -->
  <div class="stats">
    <div class="stat">
      <div class="stat-num">{{total_anime}}</div>
      <div class="stat-lbl">Titles</div>
    </div>
    <div class="stat">
      <div class="stat-num">{{total_genres}}</div>
      <div class="stat-lbl">Genres</div>
    </div>
    {% if total_types %}
    <div class="stat">
      <div class="stat-num">{{total_types}}</div>
      <div class="stat-lbl">Types</div>
    </div>
    {% endif %}
  </div>

</div>

<script>
function updateSlider(el){
  const val = parseFloat(el.value);
  document.getElementById('ratingVal').textContent = val.toFixed(1);
  const pct = ((val-1)/9*100).toFixed(1)+'%';
  el.style.setProperty('--val', pct);
}
updateSlider(document.getElementById('ratingSlider'));
</script>
</body>
</html>"""


# ──────────────────────────────────────────────
#  RESULT PAGE
# ──────────────────────────────────────────────
RESULT_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1.0"/>
<title>Results – AniFind</title>
<link href="https://fonts.googleapis.com/css2?family=Cinzel+Decorative:wght@700&family=Outfit:wght@300;400;600;700&display=swap" rel="stylesheet"/>
<style>
  *{margin:0;padding:0;box-sizing:border-box;}

  :root{
    --accent:#ff4757;
    --accent2:#ffa502;
    --gold:#f1c40f;
    --glass:rgba(8,10,18,0.78);
    --card-bg:rgba(20,24,40,0.85);
    --border:rgba(255,255,255,0.08);
  }

  body{
    min-height:100vh;
    font-family:'Outfit',sans-serif;
    color:#fff;
    overflow-x:hidden;
    background:
      linear-gradient(rgba(0,0,0,0.68),rgba(0,0,0,0.75)),
      url('https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTUhWgCTJwwWJY8zLBkvNsP9tnr1SmQW8LtpQ&s')
      center/cover no-repeat fixed;
  }

  /* grain */
  body::before{
    content:'';position:fixed;inset:0;
    background-image:url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noise)' opacity='0.04'/%3E%3C/svg%3E");
    pointer-events:none;z-index:0;opacity:.5;
  }

  .page{
    position:relative;z-index:1;
    padding:50px 24px 60px;
    max-width:1200px;margin:0 auto;
  }

  /* ── header ── */
  .header{
    text-align:center;margin-bottom:42px;
    animation:fadeDown .6s ease both;
  }
  .header h1{
    font-family:'Cinzel Decorative',serif;
    font-size:clamp(22px,4vw,40px);
    background:linear-gradient(135deg,#fff 30%,var(--accent2));
    -webkit-background-clip:text;-webkit-text-fill-color:transparent;
    margin-bottom:8px;
  }
  .header .meta{
    font-size:14px;color:rgba(255,255,255,.45);letter-spacing:2px;text-transform:uppercase;
  }
  .header .meta span{color:var(--accent2);font-weight:600;}

  /* ── filter summary pills ── */
  .pills{
    display:flex;flex-wrap:wrap;justify-content:center;gap:8px;
    margin-bottom:36px;
    animation:fadeDown .6s .1s ease both;
  }
  .pill{
    padding:5px 14px;border-radius:20px;font-size:12px;letter-spacing:1px;
    text-transform:uppercase;
    background:rgba(255,255,255,.07);
    border:1px solid rgba(255,255,255,.12);
  }
  .pill.active{background:rgba(255,71,87,.18);border-color:var(--accent);}

  /* ── table wrapper ── */
  .table-wrap{
    background:var(--glass);
    border:1px solid var(--border);
    backdrop-filter:blur(20px);
    border-radius:18px;
    overflow:hidden;
    box-shadow:0 30px 80px rgba(0,0,0,.5);
    animation:riseUp .7s .2s cubic-bezier(.22,1,.36,1) both;
  }

  table{width:100%;border-collapse:collapse;}

  thead tr{
    background:linear-gradient(135deg,rgba(255,71,87,.3),rgba(192,57,43,.3));
    border-bottom:1px solid rgba(255,71,87,.3);
  }
  th{
    padding:16px 20px;text-align:left;
    font-size:11px;letter-spacing:3px;text-transform:uppercase;
    color:rgba(255,255,255,.7);font-weight:600;
    cursor:pointer;user-select:none;
    transition:color .2s;
  }
  th:hover{color:var(--accent2);}
  th .sort-arrow{opacity:.4;font-size:10px;margin-left:4px;}
  th.sorted .sort-arrow{opacity:1;color:var(--accent2);}

  tbody tr{
    border-bottom:1px solid rgba(255,255,255,.04);
    transition:background .15s,transform .15s;
    animation:rowIn .4s ease both;
  }
  tbody tr:hover{
    background:rgba(255,255,255,.05);
    transform:translateX(4px);
  }
  tbody tr:last-child{border-bottom:none;}

  td{padding:15px 20px;vertical-align:middle;font-size:14px;}

  /* rank column */
  .rank{
    font-size:11px;font-weight:700;color:rgba(255,255,255,.25);
    width:40px;text-align:center;
  }
  tbody tr:nth-child(1) .rank{color:var(--gold);font-size:16px;}
  tbody tr:nth-child(2) .rank{color:#bdc3c7;font-size:14px;}
  tbody tr:nth-child(3) .rank{color:#cd6133;font-size:13px;}

  /* title */
  .title{font-weight:600;color:#fff;font-size:15px;}
  .subtitle{font-size:12px;color:rgba(255,255,255,.35);margin-top:2px;}

  /* genre pills inside table */
  .genre-tags{display:flex;flex-wrap:wrap;gap:4px;}
  .genre-tag{
    padding:3px 8px;border-radius:4px;font-size:10px;letter-spacing:.5px;
    background:rgba(255,165,2,.12);border:1px solid rgba(255,165,2,.25);
    color:var(--accent2);
  }

  /* type badge */
  .type-badge{
    display:inline-block;padding:4px 10px;border-radius:6px;
    font-size:11px;font-weight:600;letter-spacing:1px;text-transform:uppercase;
    background:rgba(255,71,87,.15);border:1px solid rgba(255,71,87,.25);color:var(--accent);
  }

  /* rating bar */
  .rating-cell{min-width:120px;}
  .rating-top{display:flex;align-items:center;gap:8px;margin-bottom:5px;}
  .rating-num{font-size:16px;font-weight:700;color:var(--gold);}
  .stars{font-size:11px;color:rgba(255,200,0,.6);letter-spacing:-1px;}
  .rating-bar{height:4px;border-radius:2px;background:rgba(255,255,255,.1);overflow:hidden;}
  .rating-fill{height:100%;border-radius:2px;background:linear-gradient(90deg,var(--accent),var(--accent2));}

  /* episodes + members */
  .meta-small{font-size:12px;color:rgba(255,255,255,.4);}
  .meta-val{color:rgba(255,255,255,.75);font-weight:600;}

  /* ── bottom bar ── */
  .bottom-bar{
    margin-top:32px;display:flex;justify-content:center;gap:14px;flex-wrap:wrap;
    animation:fadeUp .6s .4s ease both;
  }
  .btn{
    padding:13px 28px;border-radius:10px;border:none;cursor:pointer;
    font-family:'Outfit',sans-serif;font-size:14px;font-weight:600;
    letter-spacing:.5px;transition:transform .15s,box-shadow .15s;
  }
  .btn-back{
    background:linear-gradient(135deg,#1e90ff,#0a6abf);
    color:#fff;box-shadow:0 4px 18px rgba(30,144,255,.3);
  }
  .btn-back:hover{transform:translateY(-2px);box-shadow:0 8px 24px rgba(30,144,255,.45);}
  .btn-csv{
    background:rgba(255,255,255,.07);color:#fff;
    border:1px solid rgba(255,255,255,.15);
  }
  .btn-csv:hover{background:rgba(255,255,255,.12);transform:translateY(-2px);}

  /* no results */
  .empty{
    text-align:center;padding:80px 20px;
  }
  .empty-icon{font-size:64px;margin-bottom:16px;}
  .empty h2{font-size:22px;margin-bottom:8px;color:rgba(255,255,255,.7);}
  .empty p{font-size:14px;color:rgba(255,255,255,.35);}

  /* ── animations ── */
  @keyframes fadeDown{from{opacity:0;transform:translateY(-16px)}to{opacity:1;transform:none}}
  @keyframes riseUp{from{opacity:0;transform:translateY(24px)}to{opacity:1;transform:none}}
  @keyframes fadeUp{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
  @keyframes rowIn{from{opacity:0;transform:translateX(-8px)}to{opacity:1;transform:none}}
</style>
</head>
<body>
<div class="page">

  <!-- Header -->
  <div class="header">
    <h1>⭐ Anime Results</h1>
    <div class="meta">
      Found <span>{{result_count}}</span> titles
      {% if filter_summary %} · {{filter_summary}}{% endif %}
    </div>
  </div>

  <!-- Active filter pills -->
  <div class="pills">
    {% if search_query %}
      <span class="pill active">🔍 "{{search_query}}"</span>
    {% endif %}
    {% if genre_filter %}
      <span class="pill active">🎭 {{genre_filter}}</span>
    {% endif %}
    {% if type_filter %}
      <span class="pill active">📺 {{type_filter}}</span>
    {% endif %}
    <span class="pill active">⭐ ≥ {{min_rating}}</span>
    <span class="pill">Top {{top_n}} shown</span>
  </div>

  {% if anime_list %}
  <div class="table-wrap">
    <table id="animeTable">
      <thead>
        <tr>
          <th class="rank">#</th>
          <th onclick="sortTable(1)">Title <span class="sort-arrow">↕</span></th>
          <th onclick="sortTable(2)">Genre <span class="sort-arrow">↕</span></th>
          {% if has_type %}<th onclick="sortTable(3)">Type <span class="sort-arrow">↕</span></th>{% endif %}
          <th onclick="sortTable({{ep_col}})">Ep <span class="sort-arrow">↕</span></th>
          <th onclick="sortTable({{rating_col}})" class="sorted">Rating <span class="sort-arrow">↓</span></th>
          {% if has_members %}<th onclick="sortTable({{mem_col}})">Members <span class="sort-arrow">↕</span></th>{% endif %}
        </tr>
      </thead>
      <tbody>
        {% for row in anime_list %}
        <tr style="animation-delay:{{loop.index0 * 0.04}}s">
          <td class="rank">
            {% if loop.index == 1 %}🥇
            {% elif loop.index == 2 %}🥈
            {% elif loop.index == 3 %}🥉
            {% else %}{{loop.index}}{% endif %}
          </td>
          <td>
            <div class="title">{{row.name}}</div>
          </td>
          <td>
            <div class="genre-tags">
              {% for tag in row.genre.split(',')[:3] %}
              <span class="genre-tag">{{tag.strip()}}</span>
              {% endfor %}
              {% if row.genre.split(',')|length > 3 %}
              <span class="genre-tag">+{{row.genre.split(',')|length - 3}}</span>
              {% endif %}
            </div>
          </td>
          {% if has_type %}
          <td><span class="type-badge">{{row.type if row.type else '—'}}</span></td>
          {% endif %}
          <td class="meta-small">
            <span class="meta-val">{{row.episodes if row.episodes else '—'}}</span>
          </td>
          <td class="rating-cell">
            <div class="rating-top">
              <span class="rating-num">{{row.rating}}</span>
              <span class="stars">
                {% set full = (row.rating / 2)|int %}
                {% for i in range(full) %}★{% endfor %}{% for i in range(5 - full) %}☆{% endfor %}
              </span>
            </div>
            <div class="rating-bar">
              <div class="rating-fill" style="width:{{(row.rating / 10 * 100)|int}}%"></div>
            </div>
          </td>
          {% if has_members %}
          <td class="meta-small">
            <span class="meta-val">
              {% if row.members >= 1000000 %}{{(row.members/1000000)|round(1)}}M
              {% elif row.members >= 1000 %}{{(row.members/1000)|round(1)}}K
              {% else %}{{row.members}}{% endif %}
            </span>
          </td>
          {% endif %}
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>

  {% else %}
  <div class="empty">
    <div class="empty-icon">🔍</div>
    <h2>No Anime Found</h2>
    <p>Try relaxing your filters — lower the min rating or broaden the genre.</p>
  </div>
  {% endif %}

  <div class="bottom-bar">
    <a href="/"><button class="btn btn-back">← Back to Search</button></a>
    {% if anime_list %}
    <button class="btn btn-csv" onclick="exportCSV()">⬇ Export CSV</button>
    {% endif %}
  </div>

</div>

<script>
// ── client-side column sort ──
let sortDir = {};
function sortTable(col){
  const table = document.getElementById('animeTable');
  const tbody = table.querySelector('tbody');
  const rows  = Array.from(tbody.querySelectorAll('tr'));
  const asc   = !(sortDir[col]);
  sortDir = {};sortDir[col] = asc;

  rows.sort((a,b)=>{
    const av = a.cells[col]?.textContent.trim()||'';
    const bv = b.cells[col]?.textContent.trim()||'';
    const an = parseFloat(av), bn = parseFloat(bv);
    if(!isNaN(an)&&!isNaN(bn)) return asc ? an-bn : bn-an;
    return asc ? av.localeCompare(bv) : bv.localeCompare(av);
  });

  rows.forEach(r=>tbody.appendChild(r));
  document.querySelectorAll('th .sort-arrow').forEach(a=>a.textContent='↕');
  const header = table.querySelectorAll('th')[col];
  if(header){
    header.querySelector('.sort-arrow').textContent = asc ? '↑':'↓';
  }
}

// ── CSV export ──
function exportCSV(){
  const table = document.getElementById('animeTable');
  const rows  = Array.from(table.querySelectorAll('tr'));
  const csv   = rows.map(r=>
    Array.from(r.cells).map(c=>'"'+c.innerText.replace(/"/g,'""')+'"').join(',')
  ).join('\\n');
  const blob = new Blob([csv],{type:'text/csv'});
  const url  = URL.createObjectURL(blob);
  const a    = document.createElement('a');
  a.href=url; a.download='anime_results.csv'; a.click();
}
</script>
</body>
</html>"""


# ──────────────────────────────────────────────
#  ROUTES
# ──────────────────────────────────────────────

@app.route('/')
def home():
    return render_template_string(
        HOME_HTML,
        genres=GENRES,
        types=TYPES,
        total_anime=f"{len(anime):,}",
        total_genres=len(GENRES),
        total_types=len(TYPES) if TYPES else None,
    )


@app.route('/recommend', methods=['POST'])
def recommend():
    genre_filter  = request.form.get('genre', '').strip()
    type_filter   = request.form.get('type', '').strip()
    search_query  = request.form.get('search', '').strip()
    min_rating    = float(request.form.get('min_rating', 6.0))
    top_n         = int(request.form.get('top_n', 10))

    filtered = anime.copy()

    # Apply search
    if search_query:
        filtered = filtered[filtered['name'].str.contains(search_query, case=False, na=False)]

    # Apply genre
    if genre_filter:
        filtered = filtered[filtered['genre'].str.contains(genre_filter, case=False, na=False)]

    # Apply type
    if type_filter and 'type' in filtered.columns:
        filtered = filtered[filtered['type'].str.contains(type_filter, case=False, na=False)]

    # Apply min rating
    filtered = filtered[filtered['rating'] >= min_rating]

    # Sort by rating desc, then members desc if available
    sort_cols = ['rating']
    if 'members' in filtered.columns:
        sort_cols.append('members')
    filtered = filtered.sort_values(by=sort_cols, ascending=[False]*len(sort_cols))

    cols = ['name', 'genre', 'rating'] + extra_cols
    cols = [c for c in cols if c in filtered.columns]
    top = filtered[cols].head(top_n)

    anime_list   = top.to_dict(orient='records')
    result_count = f"{len(filtered):,}"

    # Filter summary string
    parts = []
    if search_query:  parts.append(f'"{search_query}"')
    if genre_filter:  parts.append(genre_filter)
    if type_filter:   parts.append(type_filter)
    filter_summary = ' · '.join(parts)

    # Column index helpers for JS sort
    has_type    = 'type' in top.columns
    has_eps     = 'episodes' in top.columns
    has_members = 'members' in top.columns

    # col indices: 0=rank,1=name,2=genre,3=type(opt),4=ep(opt),5=rating,6=members(opt)
    base = 3
    type_col   = base if has_type else None
    ep_col     = base + (1 if has_type else 0)
    rating_col = ep_col + (1 if has_eps else 0) + (0 if not has_eps else 0)
    # simpler: count from left
    col_order = ['rank','name','genre']
    if has_type:    col_order.append('type')
    col_order.append('episodes')
    rating_col = col_order.index('episodes') + 1   # rating is right after episodes
    ep_col     = col_order.index('episodes')
    mem_col    = rating_col + 1 if has_members else None

    return render_template_string(
        RESULT_HTML,
        anime_list=anime_list,
        result_count=result_count,
        filter_summary=filter_summary,
        search_query=search_query,
        genre_filter=genre_filter,
        type_filter=type_filter,
        min_rating=min_rating,
        top_n=top_n,
        has_type=has_type,
        has_eps=has_eps,
        has_members=has_members,
        ep_col=ep_col,
        rating_col=rating_col,
        mem_col=mem_col,
    )


# ──────────────────────────────────────────────
#  RUN
# ──────────────────────────────────────────────
if __name__ == '__main__':
    app.run(debug=True)