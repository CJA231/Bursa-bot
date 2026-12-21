"""报告页内嵌的 CSS / HTML / 小段 JS。从 main.py 拆出来，生成 HTML 时原样拼进去。"""

FOCUS_CSS = """
  /* 首页「今天关注」：新增 / 持续 / 失效 / 接近风险线 / 我的计划 */
  .focus { margin: 0.4rem 0 1rem; }
  .focus h2.section { margin-top: 0.2rem; }
  .fc-tabs { display: flex; flex-wrap: wrap; gap: 0.35rem; margin: 0.2rem 0 0.4rem; }
  .fc-tab { font: inherit; font-size: var(--fs-sm); padding: 0.3rem 0.65rem; border: 1px solid var(--border); border-radius: 999px; background: var(--surface); color: var(--text-secondary); cursor: pointer; }
  .fc-tab b { color: var(--text-primary); font-variant-numeric: tabular-nums; margin-left: 0.15rem; }
  .fc-tab[aria-selected="true"] { border-color: var(--ema); color: var(--text-primary); background: color-mix(in srgb, var(--ema) 12%, transparent); }
  .fc-tab.warn b { color: var(--down); }
  .fc-help { margin: 0 0 0.4rem; font-size: var(--fs-xs); color: var(--muted); }
  .fc-list { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.4rem; }
  .fc-row { display: grid; gap: 0.15rem; width: 100%; text-align: left; font: inherit; padding: 0.5rem 0.65rem; border: 1px solid var(--border); border-radius: 10px;
    background: var(--surface); color: var(--text-primary); cursor: pointer; }
  .fc-row:hover { background: var(--page); }
  .fc-row:focus-visible { outline: 2px solid var(--ema); outline-offset: 1px; }
  .fc-h { display: flex; align-items: baseline; gap: 0.4rem; }
  .fc-h small { color: var(--muted); font-size: var(--fs-xs); }
  .fc-px { margin-left: auto; font-variant-numeric: tabular-nums; font-size: var(--fs-md); }
  .fc-px i { font-style: normal; font-size: var(--fs-xs); }
  .fc-l { font-size: var(--fs-xs); color: var(--text-secondary); line-height: 1.45; }
  .fc-p { font-size: var(--fs-xs); font-variant-numeric: tabular-nums; }
  .fc-p small { color: var(--muted); } .nw { white-space: nowrap; }
  .fc-live { font-style: normal; color: var(--ema); }
  /* 详情里的计划：触发理由 → 入场计划 → 失效条件 → 后续变化 */
  .sv-plan { margin: 0 0 0.8rem; padding: 0.6rem 0.75rem; border: 1px solid color-mix(in srgb, var(--ema) 40%, var(--border)); border-radius: 10px; font-size: var(--fs-sm); }
  .sp-flow { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.55rem; counter-reset: sp; }
  .sp-flow > li { display: grid; grid-template-columns: 4.6rem minmax(0, 1fr); gap: 0.5rem; counter-increment: sp; }
  .sp-flow h5 { margin: 0; font-size: var(--fs-xs); font-weight: 600; color: var(--text-secondary); }
  .sp-flow h5::before { content: counter(sp) "  "; color: var(--muted); font-weight: 400; }
  .sp-flow p { margin: 0; }
  .sp-plan { font-variant-numeric: tabular-nums; font-size: var(--fs-md); }
  .sp-sub, .sp-hist { color: var(--muted); font-size: var(--fs-xs); }
  .sp-hist { margin: 0.5rem 0 0 !important; padding-top: 0.4rem; border-top: 1px dashed var(--border); }
  .sp-tags { display: flex; flex-wrap: wrap; gap: 0.25rem; list-style: none; margin: 0.3rem 0 0; padding: 0; }
  .sp-tags li { font-size: var(--fs-xs); padding: 0.05rem 0.4rem; border: 1px solid var(--border); border-radius: 999px; color: var(--text-secondary); }
  .sp-acts { display: flex; gap: 0.4rem; margin-top: 0.4rem; }
  .sp-more { margin-top: 0.3rem; color: var(--muted); font-size: var(--fs-xs); } .sp-more ul { margin: 0.25rem 0 0; padding-left: 1.1rem; }
  @media (max-width: 640px) { .sp-flow > li { grid-template-columns: 1fr; gap: 0.15rem; } }
"""

UI_CSS = """
  /* 有些元素自己的 class 写了 display: flex，会盖掉浏览器默认的 [hidden] { display: none }，这里统一强制一下 */
  [hidden] { display: none !important; }
  .ico { width: 18px; height: 18px; fill: none; stroke: currentColor; stroke-width: 1.4; stroke-linecap: round; stroke-linejoin: round; flex-shrink: 0; }
  .ico .f { fill: currentColor; }
  .ico .f2 { fill: currentColor; opacity: 0.25; stroke: none; }
  .ico .thick { stroke-width: 2.4; }
  .hint { font-size: var(--fs-xs); color: var(--muted); line-height: 1.7; margin: 0.4rem 0 0.6rem; }
  .hint code, .ind-row code {
    font-family: var(--font);
    background: var(--page);
    padding: 0.05rem 0.3rem;
    border-radius: 3px;
    font-size: inherit;
  }
  .btn-danger { color: var(--down) !important; display: inline-flex; align-items: center; gap: 0.3rem; }
  .btn-danger .ico { width: 13px; height: 13px; }
  .btn-primary { background: var(--text-primary) !important; color: var(--surface) !important; border-color: var(--text-primary) !important; }
  .form-error { color: var(--down); font-size: var(--fs-sm); margin: 0.4rem 0; }

  /* ---- 对话框 (指标库、指标设置、图表设置) ---- */
  html.dlg-open { overflow: hidden; }
  .dlg-overlay {
    position: fixed; inset: 0; z-index: 50;
    background: rgba(0, 0, 0, 0.45);
    display: flex; align-items: center; justify-content: center;
    padding: 1rem;
  }
  .dlg {
    background: var(--surface);
    color: var(--text-primary);
    border: 1px solid var(--border);
    border-radius: 12px;
    box-shadow: 0 20px 60px rgba(0, 0, 0, 0.35);
    width: min(440px, 100%);
    max-height: min(86vh, 760px);
    max-height: min(86dvh, 760px);
    display: flex; flex-direction: column;
    overflow: hidden;
  }
  .dlg.dlg-ind { width: min(960px, 100%); height: min(86vh, 720px); height: min(86dvh, 720px); }
  .dlg-head { display: flex; align-items: center; justify-content: space-between; padding: 0.9rem 1rem 0.6rem; }
  .dlg-head h3 { margin: 0; font-size: var(--fs-lg); }
  .dlg-x { background: none; border: none; color: var(--text-secondary); font-size: var(--fs-xxl); line-height: 1; cursor: pointer; padding: 0.1rem 0.4rem; border-radius: 6px; }
  .dlg-x:hover { background: var(--page); color: var(--text-primary); }
  .dlg-body { padding: 0 1rem 1rem; overflow: auto; flex: 1; min-height: 0; }
  .dlg-foot { display: flex; align-items: center; gap: 0.5rem; padding: 0.7rem 1rem; border-top: 1px solid var(--border); }
  .dlg-foot .grow { flex: 1; }
  .dlg button:not(.dlg-x):not(.ind-row-main):not(.ind-nav-item):not(.ind-star):not([role="tab"]):not(.rl-btn):not(.info-btn),
  .dlg select, .dlg input[type="text"], .dlg input[type="number"], .dlg input[type="search"], .dlg textarea {
    font: inherit; font-size: var(--fs-md); color: var(--text-primary);
    background: var(--page); border: 1px solid var(--border); border-radius: 6px; padding: 0.4rem 0.65rem;
  }
  .dlg button { cursor: pointer; }
  .dlg input[type="color"] { width: 34px; height: 26px; border: 1px solid var(--border); border-radius: 5px; padding: 0; background: none; cursor: pointer; }
  .dlg label { display: flex; flex-direction: column; gap: 0.25rem; font-size: var(--fs-sm); color: var(--text-secondary); }

  /* 指标库对话框: 左边分类导航，右边列表 (手机上导航变成上方一排可滑动的标签) */
  .ind-dlg { display: flex; flex-direction: column; height: 100%; gap: 0.6rem; }
  .ind-dlg-top { display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center; }
  .ind-search { flex: 1 1 260px; }
  .ind-place { display: flex; align-items: center; gap: 0.3rem; font-size: var(--fs-xs); color: var(--text-secondary); }
  .dlg .ind-place button { border-radius: 999px !important; padding: 0.2rem 0.7rem !important; font-size: var(--fs-xs) !important; }
  /* 上面那条通用按钮样式的优先级很高 (一串 :not)，这里要用 !important 才盖得过 */
  .dlg .ind-place button[aria-checked="true"] { background: var(--text-primary) !important; color: var(--surface) !important; border-color: var(--text-primary) !important; }
  .ind-dlg-main { display: flex; gap: 0.75rem; flex: 1; min-height: 0; }
  .ind-nav { flex: 0 0 170px; overflow: auto; border-right: 1px solid var(--border); padding-right: 0.5rem; }
  .ind-nav-title { font-size: var(--fs-xs); color: var(--muted); margin: 0.6rem 0.4rem 0.25rem; }
  .ind-nav-item {
    display: flex; align-items: center; gap: 0.5rem; width: 100%; text-align: left;
    font: inherit; font-size: var(--fs-md); color: var(--text-primary);
    background: none; border: none; border-radius: 6px; padding: 0.4rem 0.5rem;
  }
  .ind-nav-item.sub { padding-left: 1.6rem; font-size: var(--fs-sm); color: var(--text-secondary); }
  .ind-nav-item:hover { background: var(--page); }
  .ind-nav-item.active { background: var(--page); font-weight: 600; box-shadow: inset 3px 0 0 var(--text-primary); }
  .ind-nav-ico { width: 1rem; text-align: center; color: var(--muted); }
  .ind-pane { flex: 1; overflow: auto; min-width: 0; }
  .ind-pane-head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.5rem; margin: 0.3rem 0; }
  .ind-pane-head h4 { margin: 0; font-size: var(--fs-lg); }
  .head-actions { display: flex; gap: 0.4rem; flex-wrap: wrap; }
  .ind-sub-head { font-size: var(--fs-xs); color: var(--muted); margin: 0.8rem 0 0.2rem; }
  .ind-list { display: flex; flex-direction: column; }
  .ind-row {
    display: grid; grid-template-columns: 1.8rem minmax(0, 1.4fr) minmax(0, 1fr) auto; align-items: center;
    gap: 0.4rem; padding: 0.15rem 0.3rem; border-radius: 6px;
  }
  .ind-row:hover, .ind-row:focus-within { background: var(--page); }
  .ind-row.active { background: color-mix(in srgb, var(--ema) 10%, transparent); }
  .ind-star { background: none; border: none; font-size: var(--fs-lg); color: var(--muted); padding: 0.2rem; }
  .ind-star.on { color: #f5a623; }
  .ind-star.static { text-align: center; }
  .ind-row-main { display: flex; align-items: center; gap: 0.4rem; background: none; border: none; font: inherit; color: var(--text-primary); text-align: left; padding: 0.45rem 0.2rem; min-width: 0; }
  .ind-row-name { font-size: var(--fs-md); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .ind-badge { font-size: var(--fs-xs); color: var(--up); border: 1px solid currentColor; border-radius: 999px; padding: 0 0.35rem; white-space: nowrap; }
  .ind-row-cat { font-size: var(--fs-xs); color: var(--muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .ind-row-actions { display: flex; gap: 0.25rem; opacity: 0; }
  .ind-row:hover .ind-row-actions, .ind-row:focus-within .ind-row-actions, .ind-row-actions.always { opacity: 1; }
  .dlg .ind-row-actions button { padding: 0.15rem 0.45rem; font-size: var(--fs-xs); display: inline-flex; align-items: center; }
  .ind-row-info { grid-column: 2 / -1; font-size: var(--fs-xs); color: var(--text-secondary); line-height: 1.6; padding: 0 0.2rem 0.5rem; }
  .ind-empty { color: var(--muted); font-size: var(--fs-md); padding: 1rem 0.3rem; }
  .script-form { display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: flex-end; margin: 0.4rem 0 0.8rem; }
  .script-form .grow { flex: 1 1 220px; }
  .script-form .hint, .script-form .form-error { flex-basis: 100%; margin: 0; }

  /* 单个指标设置: 输入 / 样式 两页 */
  .ind-set, .chart-set { display: flex; flex-direction: column; gap: 0.7rem; }
  .tabs { display: flex; gap: 1rem; border-bottom: 1px solid var(--border); margin-bottom: 0.2rem; }
  .tabs [role="tab"] { background: none; border: none; font: inherit; font-size: var(--fs-md); color: var(--text-secondary); padding: 0.4rem 0; border-bottom: 2px solid transparent; cursor: pointer; }
  .tabs [role="tab"][aria-selected="true"] { color: var(--text-primary); border-bottom-color: var(--text-primary); font-weight: 600; }
  .tab-page { display: flex; flex-direction: column; gap: 0.7rem; }
  .ind-set textarea { font-family: var(--font); resize: vertical; }
  .dlg label.color-row { flex-direction: row; align-items: center; justify-content: space-between; font-size: var(--fs-md); color: var(--text-primary); }
  .dlg label.check { flex-direction: row; align-items: center; gap: 0.4rem; font-size: var(--fs-md); color: var(--text-primary); }
  .seg { display: flex; align-items: center; gap: 0.8rem; font-size: var(--fs-md); }
  .seg > span { color: var(--text-secondary); font-size: var(--fs-sm); }
  .dlg .seg label { flex-direction: row; align-items: center; gap: 0.3rem; color: var(--text-primary); font-size: var(--fs-md); }
  .color-grid { display: flex; flex-direction: column; gap: 0.6rem; }

  .bb-toast {
    position: fixed; left: 50%; bottom: 1.5rem; transform: translate(-50%, 1rem); z-index: 60;
    background: var(--text-primary); color: var(--surface); font-size: var(--fs-sm);
    padding: 0.5rem 0.9rem; border-radius: 999px; opacity: 0; pointer-events: none; transition: opacity 0.2s, transform 0.2s;
    max-width: calc(100vw - 2rem);
  }
  .bb-toast.show { opacity: 1; transform: translate(-50%, 0); }

  /* 页面最下方固定的搜索栏 (report.js 生成)；打开对话框时藏起来 */
  .dock {
    position: fixed; left: 0; right: 0; bottom: 0; z-index: 40;
    padding: 0.5rem 1rem calc(0.5rem + env(safe-area-inset-bottom));
    background: var(--surface); border-top: 1px solid var(--border); box-shadow: 0 -4px 16px rgba(0, 0, 0, 0.08);
  }
  html.dlg-open .dock { display: none; }
  html.has-dock body { padding-bottom: 5.5rem; }
  html.has-dock .bb-toast { bottom: 5rem; }
  .dock-inner { position: relative; max-width: 640px; margin: 0 auto; }
  .dock-inner::before {
    content: ""; position: absolute; left: 0.95rem; bottom: 0.9rem; width: 15px; height: 15px; pointer-events: none; background: var(--muted);
    -webkit-mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Ccircle cx='7' cy='7' r='5' fill='none' stroke='%23000' stroke-width='1.8'/%3E%3Cpath d='M11 11l3.5 3.5' stroke='%23000' stroke-width='1.8' stroke-linecap='round'/%3E%3C/svg%3E") center / contain no-repeat;
    mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Ccircle cx='7' cy='7' r='5' fill='none' stroke='%23000' stroke-width='1.8'/%3E%3Cpath d='M11 11l3.5 3.5' stroke='%23000' stroke-width='1.8' stroke-linecap='round'/%3E%3C/svg%3E") center / contain no-repeat;
  }
  #dock-input {
    width: 100%; font: inherit; font-size: 16px; /* 16px: iPhone 点输入框才不会自动放大页面 */
    padding: 0.6rem 1rem 0.6rem 2.3rem; border-radius: 999px; border: 1px solid var(--border);
    background: var(--page); color: var(--text-primary);
  }
  #dock-input:focus { outline: 2px solid var(--ema); outline-offset: 0; }
  .dock-list {
    position: absolute; left: 0; right: 0; bottom: calc(100% + 0.45rem); margin: 0; padding: 0.3rem; list-style: none;
    background: var(--surface); border: 1px solid var(--border); border-radius: 12px; box-shadow: 0 -8px 24px rgba(0, 0, 0, 0.18);
    max-height: 50vh; max-height: 50dvh; overflow-y: auto;
  }
  .dock-list li { display: flex; align-items: baseline; gap: 0.5rem; padding: 0.55rem 0.65rem; border-radius: 8px; cursor: pointer; font-size: var(--fs-md); }
  .dock-list li[aria-selected="true"], .dock-list li[role="option"]:hover { background: var(--page); }
  .dock-code { color: var(--muted); font-size: var(--fs-xs); }
  .dock-sig { font-size: var(--fs-xs); color: var(--ema); border: 1px solid currentColor; border-radius: 4px; padding: 0 0.25rem; }
  .dock-price { margin-left: auto; font-variant-numeric: tabular-nums; font-weight: 600; }
  .dock-chg { min-width: 4.2em; text-align: right; font-size: var(--fs-sm); font-variant-numeric: tabular-nums; }
  .dock-list li.dock-empty { color: var(--muted); cursor: default; font-size: var(--fs-sm); }

  /* iPhone: 输入框字号小于 16px 时，一点进去 Safari 就会自动放大整页，对话框顶部 (标题、×) 跟着被推到屏幕外
     ("指标、模板"对话框一打开就把光标放进搜索框，所以一开就被切掉)。没有鼠标的设备上输入框一律 16px，
     report.js 也不再一打开对话框就把光标放进输入框 */
  @media (hover: none) {
    .dlg input[type="text"], .dlg input[type="number"], .dlg input[type="search"], .dlg select, .dlg textarea,
    .tpl-name, #table-filter, .table-sort { font-size: 16px; }
  }

  @media (max-width: 640px) {
    /* 从底部弹出；万一对话框比看得到的区域还高，margin-top: auto 会让它改成贴着顶部 (多出来的在下面，
       里面本来就能滚动)，标题和 × 永远在屏幕里 —— 以前 align-items: flex-end 会把多出来的部分挤到屏幕上方 */
    .dlg-overlay { padding: 0; align-items: flex-start; }
    /* dvh = 实际看得到的高度。iPhone Safari 的 vh 是按底部网址栏收起来算的，网址栏还在时对话框比屏幕高，
       顶部 (股票名称、代码、关闭按钮) 会被挤出屏幕外；不支持 dvh 的旧浏览器用前面那个 vh */
    .dlg { width: 100%; margin-top: auto; max-height: 92vh; max-height: 92dvh; border-radius: 14px 14px 0 0; }
    .dlg.dlg-ind { height: 92vh; height: 92dvh; }
    .ind-dlg-main { flex-direction: column; gap: 0.4rem; }
    .ind-nav { flex: 0 0 auto; display: flex; gap: 0.3rem; overflow-x: auto; border-right: none; border-bottom: 1px solid var(--border); padding: 0 0 0.4rem; scrollbar-width: none; }
    .ind-nav-group { display: contents; }
    .ind-nav-title { display: none; }
    .ind-nav-item, .ind-nav-item.sub { width: auto; flex: 0 0 auto; padding: 0.3rem 0.7rem; border: 1px solid var(--border); border-radius: 999px; font-size: var(--fs-sm); color: var(--text-primary); }
    .ind-nav-item.active { box-shadow: none; background: var(--text-primary); color: var(--surface); }
    .ind-nav-ico { display: none; }
    .ind-row { grid-template-columns: 1.8rem minmax(0, 1fr) auto; }
    .ind-row-cat { grid-column: 2 / 3; grid-row: 2; margin-top: -0.35rem; padding-bottom: 0.3rem; }
    .ind-row-actions { opacity: 1; grid-row: 1; grid-column: 3; }
  }
"""

TABLE_CSS = """
  /* ---- "其余股票" 表格: 参考 TradingView 选股器，紧凑行 + 代码徽章 + 迷你走势图 ---- */
  .table-toolbar { display: flex; align-items: center; flex-wrap: wrap; gap: 0.5rem 0.75rem; margin-bottom: 0.6rem; }
  /* 快速筛选 (可以同时按几个，条件叠加)；搜索统一用页面最下方的搜索栏 */
  .tf-chips { display: flex; flex-wrap: wrap; gap: 0.35rem; flex: 1 1 auto; min-width: 0; }
  .tf-chip {
    font: inherit; font-size: var(--fs-xs); line-height: 1; padding: 0.42rem 0.7rem; border-radius: 999px; cursor: pointer;
    color: var(--text-secondary); background: var(--surface); border: 1px solid var(--border); white-space: nowrap;
  }
  /* 信号筛选：展开后跟上面的快速筛选一样，一行一行、左右滑动，不装在框里、不撑宽页面 */
  .sig-panel { display: grid; grid-template-columns: minmax(0, 1fr); gap: 0.4rem; margin: 0 0 0.6rem; min-width: 0; max-width: 100%; }
  .sig-panel[hidden] { display: none; } .sig-grp { display: flex; align-items: center; gap: 0.5rem; min-width: 0; }
  .sig-l { flex: none; font-size: var(--fs-xs); color: var(--text-secondary); } .sig-sep { flex: none; width: 1px; align-self: stretch; background: var(--border); margin: 0 0.1rem; }
  .sig-panel .tf-chips { flex: 1 1 0; min-width: 0; flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; padding-bottom: 2px; -webkit-overflow-scrolling: touch;
    -webkit-mask-image: linear-gradient(90deg, #000 92%, transparent); mask-image: linear-gradient(90deg, #000 92%, transparent); }
  .sig-panel .tf-chips::-webkit-scrollbar { display: none; } .sig-panel .tf-chip { flex: none; } .sig-note { margin: 0; font-size: var(--fs-xs); color: var(--text-secondary); }
  .tf-chip:hover { color: var(--text-primary); border-color: color-mix(in srgb, var(--text-primary) 30%, transparent); }
  .tf-chip[aria-pressed="true"] { color: var(--surface); background: var(--text-primary); border-color: var(--text-primary); }
  .table-count { color: var(--muted); font-size: var(--fs-sm); margin-left: auto; }
  #watchlist-table tbody tr.is-watched .ticker::before { content: "★ "; color: #d9a400; }
  #watchlist-table tbody tr { cursor: pointer; }
  #watchlist-table tbody tr:focus-visible { outline: 2px solid var(--ema); outline-offset: -2px; }
  .table-sort { display: none; font: inherit; font-size: var(--fs-sm); color: var(--text-primary); background: var(--surface); border: 1px solid var(--border); border-radius: 6px; padding: 0.35rem 0.4rem; }
  /* 电脑: 表格撑满整个页面宽度 */
  table.data-table { font-size: var(--fs-sm); width: 100%; }
  table.data-table th, table.data-table td { padding: 0.38rem 0.6rem; line-height: 1.3; }
  table.data-table th { font-weight: 500; font-size: var(--fs-xs); }
  table.data-table th[data-type="none"] { cursor: default; }
  .num { text-align: right; font-variant-numeric: tabular-nums; }
  th.num { text-align: right; }
  /* 序号列：用 CSS 计数器生成，排序/搜索之后会自动重新从 1 开始编号 (被搜索隐藏的行不计数) */
  #watchlist-table tbody { counter-reset: row; }
  #watchlist-table tbody tr { counter-increment: row; }
  #watchlist-table td.idx-cell::before { content: counter(row); }
  .idx-cell {
    position: sticky;
    left: 0;
    z-index: 2;
    width: 2.6rem;
    min-width: 2.6rem;
    max-width: 2.6rem;
    text-align: right;
    color: var(--muted);
    background: var(--surface);
    font-variant-numeric: tabular-nums;
  }
  table.data-table tbody tr:hover td.idx-cell { background: var(--page); }
  /* 股票列在手机上横向滑动时固定在左边 (紧贴在序号列右边) */
  .stock-cell {
    position: sticky;
    left: 2.6rem;
    z-index: 1;
    background: var(--surface);
    max-width: 150px;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  table.data-table tbody tr:hover td.stock-cell { background: var(--page); }
  .ticker {
    display: inline-block;
    background: var(--page);
    border: 1px solid var(--border);
    border-radius: 4px;
    padding: 0.05rem 0.35rem;
    font-size: var(--fs-xs);
    font-weight: 600;
    letter-spacing: 0.02em;
    margin-right: 0.35rem;
    vertical-align: middle;
  }
  .stock-code { color: var(--muted); font-size: var(--fs-xs); vertical-align: middle; }
  .new-badge, .tick-badge {
    display: inline-block; margin-left: 0.35rem; padding: 0 0.3rem; border-radius: 3px; vertical-align: middle; white-space: nowrap;
    font-size: var(--fs-xs); font-weight: 600; color: var(--ema); border: 1px solid color-mix(in srgb, var(--ema) 50%, transparent);
  }
  .tick-badge { color: #b26b00; border-color: color-mix(in srgb, #d08a00 50%, transparent); font-weight: 500; }
  .relvol-odd { color: var(--muted); font-style: italic; }
  .unit { color: var(--muted); font-size: var(--fs-xs); margin-left: 2px; }
  .spark-cell { padding-top: 0.15rem; padding-bottom: 0.15rem; width: 18%; }
  .spark { display: block; width: 100%; min-width: 72px; max-width: 220px; height: 28px; }
  .spark polyline { fill: none; stroke-width: 1.3; stroke-linejoin: round; vector-effect: non-scaling-stroke; }
  .spark-up polyline { stroke: var(--up); }
  .spark-down polyline { stroke: var(--down); }
  .spark-flat polyline { stroke: var(--muted); }
  .spark line { stroke: var(--muted); stroke-width: 0.6; stroke-dasharray: 2 2; vector-effect: non-scaling-stroke; }
  .relvol-high { font-weight: 600; color: var(--text-primary); }
  .pill { display: inline-block; padding: 0.05rem 0.45rem; border-radius: 999px; font-size: var(--fs-xs); font-weight: 600; }
  .pill-up { color: var(--up); background: color-mix(in srgb, var(--up) 14%, transparent); }
  .pill-down { color: var(--down); background: color-mix(in srgb, var(--down) 14%, transparent); }

  /* 手机: 不再左右滑动整张表，每一行排成两层刚好塞进屏幕宽度
     第一层  #  股票  走势  价格
     第二层     成交量  相对量  RSI  SAR  EMA20  涨跌%   (成交额在点开的图表里)
     数字一律短格式 (81.1M)，每一格超出就省略号，不会挤在一起；表头藏起来，改用"排序"下拉框 */
  @media (max-width: 640px) {
    .tf-chips { flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; flex-basis: 100%; padding-bottom: 2px;
      -webkit-mask-image: linear-gradient(90deg, #000 88%, transparent); mask-image: linear-gradient(90deg, #000 88%, transparent); }
    .tf-chips::-webkit-scrollbar { display: none; }
    .table-sort { display: block; }
    .table-count { margin-left: auto; }
    .table-wrap { overflow: visible; }
    #watchlist-table, #watchlist-table tbody { display: block; width: 100%; }
    #watchlist-table thead { display: none; }
    #watchlist-table tbody tr {
      display: grid;
      /* 各栏按内容宽度分配 (成交量 5 个字、相对量 / RSI 4 个字、SAR 标签、EMA20 最多 6 个字)，iPhone 最窄 375px 也不会被截断 */
      grid-template-columns: 1.1rem minmax(0, 1.3fr) minmax(0, 1fr) minmax(0, 1fr) minmax(0, 1.15fr) minmax(0, 1.45fr) minmax(3.5rem, auto);
      grid-template-areas:
        "idx   stock stock  stock spark spark price"
        ".     vol   relvol rsi   sar   ema   change";
      align-items: center; column-gap: 0.35rem; row-gap: 0.15rem;
      padding: 0.5rem 0.5rem; border-bottom: 1px solid var(--border);
      /* 不能用 content-visibility: auto —— 它自带 style containment，CSS 计数器会被关在每一行里，iPhone 上序号全部变成 0 */
    }
    #watchlist-table td { display: block; padding: 0; border: none; background: none; position: static; min-width: 0; max-width: none; width: auto; }
    #watchlist-table td.idx-cell { grid-area: idx; text-align: left; font-size: var(--fs-xs); }
    #watchlist-table td.stock-cell { grid-area: stock; overflow: hidden; text-overflow: ellipsis; }
    #watchlist-table td.spark-cell { grid-area: spark; }
    #watchlist-table .spark { min-width: 0; height: 24px; }
    #watchlist-table td.col-price { grid-area: price; font-weight: 600; font-size: var(--fs-md); }
    #watchlist-table td.col-change { grid-area: change; font-size: var(--fs-sm); }
    #watchlist-table td.col-vol { grid-area: vol; }
    #watchlist-table td.col-relvol { grid-area: relvol; }
    #watchlist-table td.col-rsi { grid-area: rsi; }
    #watchlist-table td.col-sar { grid-area: sar; }
    #watchlist-table td.col-ema { grid-area: ema; }
    #watchlist-table td[data-label] { text-align: left; font-size: var(--fs-xs); font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; letter-spacing: -0.01em; }
    #watchlist-table td.idx-cell { font-size: var(--fs-xs); }
    #watchlist-table td.col-price, #watchlist-table td.col-change { text-align: right; white-space: nowrap; }
    #watchlist-table td[data-label]::before { content: attr(data-label); display: block; font-size: var(--fs-xs); color: var(--muted); font-weight: 400; }
    #watchlist-table td.col-ema.change-up, #watchlist-table td.col-ema.change-down { font-weight: 600; }
    #watchlist-table .pill { padding: 0 0.35rem; font-size: var(--fs-xs); }
    #watchlist-table .ticker { font-size: var(--fs-xs); }
    #watchlist-table .unit { display: none; }
  }
"""

CARD_CSS = """
  /* ---- 筛选器: 模板名称 → 选股条件面板 (STRATEGY_CSS) → 后台信号: 股票标签 → 全局工具栏 → 卡片轮播 ---- */
  .tpl-bar { display: flex; flex-wrap: wrap; align-items: center; gap: 0.4rem; margin: 0 0 0.8rem; font-size: var(--fs-sm); color: var(--muted); }
  .tpl-name {
    font: inherit; font-size: var(--fs-md); color: var(--text-secondary);
    background: transparent; border: 1px dashed transparent; border-radius: 4px;
    padding: 0.15rem 0.35rem; width: 14em; max-width: 70vw;
  }
  .tpl-name:hover { border-color: var(--border); }
  .tpl-name:focus { outline: none; border-color: var(--muted); color: var(--text-primary); }
  .tpl-status { font-size: var(--fs-xs); color: var(--up); opacity: 0; transition: opacity 0.3s; }
  .tpl-status.show { opacity: 1; }

  .screener { background: var(--surface); border: 1px solid var(--border); border-radius: 10px; overflow: hidden; }
  /* 股票标签: 像 TradingView 顶部的分页，放不下时左右滑 */
  .sym-strip { display: flex; align-items: stretch; border-bottom: 1px solid var(--border); background: var(--page); }
  .sym-list { display: flex; overflow-x: auto; scrollbar-width: none; flex: 1; min-width: 0; scroll-behavior: smooth; }
  .sym-list::-webkit-scrollbar { display: none; }
  .sym-chip {
    flex: 0 0 auto; display: inline-flex; align-items: baseline; gap: 0.35rem;
    font: inherit; font-size: var(--fs-xs); color: var(--text-secondary);
    background: none; border: none; border-right: 1px solid var(--border);
    padding: 0.55rem 0.8rem; cursor: pointer; white-space: nowrap;
  }
  .sym-chip b { color: var(--text-primary); font-size: var(--fs-sm); }
  .chip-code { color: var(--muted); font-weight: 400; margin: 0 0.2rem; }
  .sym-chip .sym-price { font-variant-numeric: tabular-nums; }
  .sym-chip:hover { background: var(--surface); }
  .sym-chip.active { background: var(--surface); box-shadow: inset 0 -2px 0 var(--text-primary); }
  .sym-nav, .tf-arrow {
    flex: 0 0 auto; font: inherit; font-size: var(--fs-lg); line-height: 1; color: var(--text-secondary);
    background: none; border: none; padding: 0 0.5rem; cursor: pointer;
  }
  .tf-arrow:disabled { visibility: hidden; }
  .sym-nav:hover, .tf-arrow:hover { color: var(--text-primary); }

  /* 全局工具栏: 周期 | 图表类型 ▾ | ƒx 指标 | 模板 | ⚙ */
  .chart-toolbar { display: flex; align-items: center; gap: 0.4rem; padding: 0.35rem 0.5rem; border-bottom: 1px solid var(--border); }
  .tb-tf { display: flex; align-items: center; flex: 1; min-width: 0; }
  .tf-list { display: flex; gap: 0.1rem; overflow-x: auto; scroll-behavior: smooth; scrollbar-width: none; flex: 1; min-width: 0; }
  .tf-list::-webkit-scrollbar { display: none; }
  .tf-btn, .tb-btn {
    flex: 0 0 auto; display: inline-flex; align-items: center; gap: 0.3rem;
    font: inherit; font-size: var(--fs-sm); color: var(--text-secondary);
    background: transparent; border: 1px solid transparent; border-radius: 6px;
    padding: 0.28rem 0.5rem; cursor: pointer; white-space: nowrap;
  }
  .tf-btn:hover:not(:disabled), .tb-btn:hover { background: var(--page); color: var(--text-primary); }
  .tf-btn[aria-selected="true"] { background: var(--page); border-color: var(--border); color: var(--text-primary); font-weight: 600; }
  .tf-btn:disabled { opacity: 0.35; cursor: default; }
  .tb-tools { display: flex; align-items: center; gap: 0.15rem; border-left: 1px solid var(--border); padding-left: 0.4rem; }
  .tb-btn .fx { font-style: italic; font-weight: 600; font-family: Georgia, serif; }
  .tb-caret { font-size: var(--fs-xs); color: var(--muted); }
  .tb-menu-wrap { position: relative; }
  .tb-menu {
    position: absolute; top: calc(100% + 6px); left: 0; z-index: 30;
    width: 250px; max-height: min(70vh, 620px); max-height: min(70dvh, 620px); overflow: auto;
    background: var(--surface); border: 1px solid var(--border); border-radius: 10px;
    box-shadow: 0 12px 40px rgba(0, 0, 0, 0.25); padding: 0.3rem;
  }
  .tb-menu-group + .tb-menu-group { border-top: 1px solid var(--border); margin-top: 0.25rem; padding-top: 0.25rem; }
  .tb-menu-item {
    display: flex; align-items: center; gap: 0.65rem; width: 100%;
    font: inherit; font-size: var(--fs-md); color: var(--text-primary);
    background: none; border: none; border-radius: 6px; padding: 0.45rem 0.6rem; cursor: pointer; text-align: left;
  }
  .tb-menu-item:hover, .tb-menu-item:focus { background: var(--page); outline: none; }
  .tb-menu-item.on { background: var(--text-primary); color: var(--surface); }
  .tb-menu-item[aria-disabled="true"] { color: var(--muted); cursor: default; }
  .tb-menu-item small { margin-left: auto; font-size: var(--fs-xs); color: var(--muted); }

  /* 卡片轮播: 一次一张，左右滑 / ‹ › / 点股票标签 */
  .carousel { position: relative; }
  .car-track { display: flex; overflow-x: auto; scroll-snap-type: x mandatory; scrollbar-width: none; overscroll-behavior-x: contain; }
  .car-track::-webkit-scrollbar { display: none; }
  .car-track:focus-visible { outline: 2px solid var(--ema); outline-offset: -2px; }
  .card { flex: 0 0 100%; min-width: 0; scroll-snap-align: start; scroll-snap-stop: always; padding: 0.9rem 1rem 1rem; background: var(--surface); }
  /* 右上角: ‹ 1 / 12 › (放在卡片标题旁边，不会挡到图表的价格坐标) */
  .car-ctrl { position: absolute; top: 0.7rem; right: 0.8rem; z-index: 4; display: flex; align-items: center; gap: 0.25rem; }
  .car-nav {
    width: 1.9rem; height: 1.9rem; border-radius: 50%;
    font: inherit; font-size: var(--fs-xl); line-height: 1; color: var(--text-primary);
    background: var(--page); border: 1px solid var(--border); cursor: pointer;
  }
  .car-nav:hover:not(:disabled) { border-color: var(--text-secondary); }
  .car-nav:disabled { opacity: 0.3; cursor: default; }
  .car-count { min-width: 3.2em; text-align: center; font-size: var(--fs-xs); color: var(--muted); font-variant-numeric: tabular-nums; }

  .card-head { display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: 0.3rem 0.8rem; margin: 0 7.8rem 0.2rem 0; }
  .card-price { font-size: var(--fs-md); font-variant-numeric: tabular-nums; }
  .card-price b { font-size: var(--fs-lg); margin-right: 0.3rem; }
  .card-tags { margin: 0 0 0.5rem; font-size: var(--fs-xs); color: var(--muted); }
  .strat-badge { display: inline-block; font-weight: 600; font-size: var(--fs-xs); color: var(--text-primary); border: 1px solid var(--border);
    border-radius: 999px; padding: 0 0.45rem; margin-right: 0.15rem; }
  .strat-filter { display: flex; gap: 0.35rem; overflow-x: auto; scrollbar-width: none; padding: 0 0 0.5rem; }
  .strat-filter button { flex: none; font: inherit; font-size: var(--fs-sm); padding: 0.35rem 0.75rem; border-radius: 999px; cursor: pointer;
    border: 1px solid var(--border); background: var(--surface); color: var(--text-secondary); }
  .strat-filter button small { color: var(--muted); margin-left: 0.15rem; }
  .strat-filter button[aria-selected="true"] { background: var(--text-primary); border-color: var(--text-primary); color: var(--surface); }
  .strat-filter button[aria-selected="true"] small { color: inherit; opacity: 0.8; }
  .strat-filter button:disabled { opacity: 0.45; cursor: default; }
  .tf-note { margin: 0 0 0.4rem; font-size: var(--fs-xs); color: var(--down); }
  .chart-wrap { position: relative; }
  .chart { width: 100%; height: 440px; }
  /* 图表左上角的指标图例: 名称 (点一下改参数) + 数值 + 👁 ⚙ ↑ ↓ × (电脑上鼠标移过去才显示按钮，手机上一直显示) */
  .chart-legends { position: absolute; inset: 0; pointer-events: none; z-index: 3; }
  .lg-pane { position: absolute; left: 4px; right: 70px; display: flex; flex-direction: column; align-items: flex-start; gap: 1px; }
  .lg-row {
    display: inline-flex; align-items: center; gap: 0.3rem; max-width: 100%;
    font-size: var(--fs-xs); line-height: 1.5; padding: 0 0.3rem; border-radius: 4px;
    color: var(--text-secondary); background: color-mix(in srgb, var(--surface) 72%, transparent);
    pointer-events: auto; white-space: nowrap;
  }
  .lg-row.lg-error { color: var(--down); }
  .lg-row.lg-hidden { opacity: 0.55; }
  .lg-row.lg-hidden .lg-name { text-decoration: line-through; }
  .lg-swatch { width: 8px; height: 8px; border-radius: 2px; flex-shrink: 0; }
  .lg-name { flex-shrink: 0; max-width: 12em; font: inherit; color: inherit; background: none; border: none; padding: 0; cursor: pointer; overflow: hidden; text-overflow: ellipsis; border-radius: 3px; }
  .lg-name:hover { color: var(--text-primary); text-decoration: underline dotted; }
  .lg-name.lg-static { cursor: default; text-decoration: none; }
  .lg-val { font-variant-numeric: tabular-nums; display: inline-flex; gap: 0.3rem; min-width: 0; overflow: hidden; }
  .lg-ctrl { display: inline-flex; gap: 1px; }
  .lg-ctrl button {
    display: inline-flex; align-items: center; justify-content: center;
    font: inherit; font-size: var(--fs-xs); line-height: 1; width: 1.35rem; height: 1.25rem; padding: 0;
    color: var(--text-secondary); background: var(--page); border: 1px solid var(--border); border-radius: 3px; cursor: pointer;
  }
  .lg-ctrl .ico { width: 13px; height: 13px; }
  .lg-ctrl button:hover:not(:disabled) { color: var(--text-primary); }
  .lg-ctrl button[data-act="del"]:hover { color: var(--down); }
  .lg-ctrl button:disabled { opacity: 0.3; cursor: default; }
  /* 图例收起 (TradingView 的 ^) */
  .lg-foldrow { background: none; padding: 0; }
  .lg-fold { font: inherit; font-size: var(--fs-xs); line-height: 1.4; padding: 0.05rem 0.45rem; border-radius: 4px; cursor: pointer;
    color: var(--text-secondary); background: color-mix(in srgb, var(--surface) 72%, transparent); border: 1px solid var(--border); }
  .lg-fold:hover { color: var(--text-primary); }
  /* 进场计划：图表右上角三行，点一下出滚轮 */
  /* 进场计划：卡片右上角 (翻页按钮下面) 竖排三行，不放在图表里 */
  .card[data-chart] { position: relative; }
  .card > .plan-tags { position: absolute; top: 2.9rem; right: 0.8rem; z-index: 3; display: flex; flex-direction: column; align-items: stretch; gap: 0.2rem; }
  .card.has-plan .card-head, .card.has-plan .card-tags { margin-right: 8.4rem; }
  .pt-row { display: flex; align-items: baseline; justify-content: flex-end; gap: 0.3rem;
    font: inherit; font-size: var(--fs-xs); line-height: 1.45; padding: 0.08rem 0.45rem; border-radius: 6px; cursor: pointer;
    background: var(--surface); border: 1px solid var(--border); color: var(--text-secondary); white-space: nowrap; }
  .pt-row i { margin-right: auto; }
  @media (max-width: 640px) { .card > .plan-tags { top: 2.6rem; right: 0.5rem; } .card.has-plan .card-head, .card.has-plan .card-tags { margin-right: 7.9rem; } }
  .pt-row i { font-style: normal; font-weight: 600; }
  .pt-row b { font-variant-numeric: tabular-nums; color: var(--text-primary); font-weight: 600; }
  .pt-row small { font-size: var(--fs-xs); font-variant-numeric: tabular-nums; }
  .pt-e i { color: #e8a33d; } .pt-s i, .pt-s small { color: var(--down); } .pt-t i, .pt-t small { color: var(--up); }
  .pt-e small { color: #e8a33d; }
  .pt-row:hover { border-color: var(--text-secondary); }
  .pt-row:focus-visible { outline: 2px solid var(--ema); outline-offset: 1px; }
  .plan-mine { font-size: var(--fs-xs); color: #e8a33d; font-weight: 600; }
  /* 滚轮 (三列：进场 / 止损 / 目标) */
  .plan-roller .wheels { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.5rem; }
  .wheel-h { text-align: center; font-size: var(--fs-xs); font-weight: 600; margin-bottom: 0.3rem; }
  .w-e .wheel-h { color: #e8a33d; } .w-s .wheel-h { color: var(--down); } .w-t .wheel-h { color: var(--up); }
  .wheel-box { position: relative; height: 180px; border-radius: 10px; background: var(--page); overflow: hidden;
    -webkit-mask-image: linear-gradient(transparent, #000 30%, #000 70%, transparent); mask-image: linear-gradient(transparent, #000 30%, #000 70%, transparent); }
  .wheel-band { position: absolute; left: 4px; right: 4px; top: 72px; height: 36px; border-radius: 8px; background: var(--surface); border: 1px solid var(--border); pointer-events: none; }
  .wheel-list { position: relative; list-style: none; margin: 0; padding: 72px 0; height: 100%; overflow-y: auto; scroll-snap-type: y mandatory;
    overscroll-behavior: contain; scrollbar-width: none; box-sizing: border-box; outline: none; }
  .wheel-list::-webkit-scrollbar { display: none; }
  .wheel-list li { height: 36px; line-height: 36px; text-align: center; scroll-snap-align: center; font-variant-numeric: tabular-nums;
    font-size: var(--fs-lg); color: var(--muted); cursor: pointer; }
  .wheel-list li.on { color: var(--text-primary); font-weight: 600; font-size: var(--fs-lg); }
  .wheel-list:focus-visible + .wheel-band, .wheel-box:focus-within .wheel-band { border-color: var(--ema); }
  .pr-out { margin: 0.7rem 0 0.4rem; font-size: var(--fs-sm); text-align: center; color: var(--text-secondary); }
  .pr-quick { display: flex; flex-wrap: wrap; gap: 0.3rem; align-items: center; font-size: var(--fs-xs); color: var(--muted); }
  .pr-quick span { margin-left: 0.3rem; }
  .pr-quick button { font: inherit; font-size: var(--fs-xs); padding: 0.2rem 0.55rem; border-radius: 999px; cursor: pointer;
    border: 1px solid var(--border); background: var(--surface); color: var(--text-secondary); }
  .pr-quick button:hover { color: var(--text-primary); }
  /* 首页收纳 (fold.js)：标题下面一行摘要 + 展开 / 收起；顶部目录 */
  .fold-toc { position: sticky; top: 0; z-index: 30; display: flex; gap: 0.35rem; overflow-x: auto; scrollbar-width: none;
    margin: 0 -1.5rem 0.6rem; padding: 0.45rem 1.5rem; background: color-mix(in srgb, var(--page) 92%, transparent);
    backdrop-filter: blur(8px); -webkit-backdrop-filter: blur(8px); border-bottom: 1px solid var(--border); }
  .fold-toc::-webkit-scrollbar { display: none; }
  .fold-toc button { flex: 0 0 auto; font: inherit; font-size: var(--fs-sm); padding: 0.3rem 0.75rem; border-radius: 999px; cursor: pointer;
    border: 1px solid var(--border); background: var(--surface); color: var(--text-secondary); }
  .fold-toc button:hover { color: var(--text-primary); }
  .fold-toc button { flex: 1 1 0; text-align: center; padding-inline: 0.4rem; white-space: nowrap; } .fold-toc button b { color: var(--muted); font-weight: 600; margin-left: 0.1rem; }
  .fold-toc button[aria-selected="true"] { color: var(--text-primary); border-color: var(--ema); background: color-mix(in srgb, var(--ema) 12%, transparent); }
  .tab-pane[hidden] { display: none; }
  /* 今天关注：一支股票一行 (名称 + 价格，下面一行小字写关键数字) */
  .fc-row { padding: 0.4rem 0.65rem; gap: 0; } .fc-list { gap: 0.3rem; } .fc-l { font-size: var(--fs-xs); }
  /* 图表下面的条件清单 */
  .rc { margin: 0.6rem 0 0; padding-top: 0.5rem; border-top: 1px solid var(--border); } .rc:empty { display: none; }
  .rc-h { font-size: var(--fs-sm); color: var(--text-secondary); margin: 0 0 0.3rem; } .rc-h b { font-size: var(--fs-md); }
  .rc-list { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.15rem; font-size: var(--fs-sm); }
  .rc-list li { display: grid; grid-template-columns: 1.1rem minmax(0, 1fr); gap: 0.3rem; } .rc-list i { font-style: normal; font-weight: 600; }
  .rc-list li.ok i { color: var(--up); } .rc-list li.no i { color: var(--down); } .rc-list li.no span { color: var(--muted); }
  .fold-bar { display: flex; align-items: center; gap: 0.5rem 0.9rem; width: 100%; margin: 0.2rem 0 0.9rem; padding: 0.55rem 0.8rem;
    font: inherit; text-align: left; cursor: pointer; color: var(--text-secondary); background: var(--surface);
    border: 1px solid var(--border); border-radius: 10px; }
  .fold-bar.open { margin: 0 0 0.5rem; padding: 0.2rem 0.1rem; background: none; border-color: transparent; justify-content: flex-end; }
  .fold-bar:hover .fold-tg { color: var(--text-primary); }
  .fold-bar:focus-visible { outline: 2px solid var(--ema); outline-offset: 2px; }
  .fold-sum { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0.3rem 1rem; min-width: 0; flex: 1 1 auto; }
  .fold-bar.open .fold-sum { display: none; }
  .fold-kv { display: inline-flex; align-items: baseline; gap: 0.35rem; font-size: var(--fs-sm); white-space: nowrap; }
  .fold-kv i { font-style: normal; color: var(--muted); font-size: var(--fs-xs); }
  .fold-kv b { color: var(--text-primary); font-variant-numeric: tabular-nums; font-weight: 600; }
  .fold-kv small { font-size: var(--fs-xs); margin-left: 0.15rem; }
  .fold-hint { font-size: var(--fs-xs); color: var(--muted); }
  .fold-tg { flex: 0 0 auto; margin-left: auto; font-size: var(--fs-xs); color: var(--muted); white-space: nowrap; }
  #sec-backtest .fold-bar { margin-top: 0.5rem; }
  @media (max-width: 640px) { .fold-toc { margin-inline: -1rem; padding-inline: 1rem; } }
  @media (hover: hover) {
    .lg-row .lg-ctrl { display: none; }
    .lg-row:hover .lg-ctrl, .lg-row:focus-within .lg-ctrl { display: inline-flex; }
  }
  /* 手机 (没有鼠标): 点名称 = 打开设置；点这一行其他地方 = 展开 👁 ⚙ ↑ ↓ × (展开时先把数值藏起来，才放得下) */
  @media (hover: none) {
    .lg-row .lg-ctrl { display: none; }
    .lg-row.open .lg-ctrl { display: inline-flex; }
    .lg-row.open .lg-val { display: none; }
    .lg-name { max-width: 9em; }
    .lg-ctrl button { width: 1.7rem; height: 1.55rem; }
  }
  /* 图表下方的数据 (quote): 第一行是十字光标所在那根K线，下面是日线数据 */
  .quote { margin-top: 0.5rem; border-top: 1px solid var(--border); padding-top: 0.45rem; font-size: var(--fs-xs); }
  .quote-live { display: flex; flex-wrap: wrap; gap: 0.2rem 0.7rem; color: var(--text-secondary); font-variant-numeric: tabular-nums; min-height: 1.2em; }
  .quote-live b { color: var(--text-primary); font-weight: 600; }
  .quote-live .ql-time { color: var(--muted); }
  .chart-set .set-h { margin: 1rem 0 0.4rem; font-size: var(--fs-md); } .grid-set { display: grid; gap: 0.5rem; }
  .grid-set .check { display: flex; flex-direction: row; align-items: center; gap: 0.5rem; font-size: var(--fs-md); color: var(--text-primary); }
  /* 我的持仓 vs 信号 */
  .hold-form { display: grid; grid-template-columns: 1.3fr 1fr 1fr auto; gap: 0.4rem 0.5rem; align-items: end; margin: 0 0 0.6rem; } .hold-form .hold-code { grid-column: 1 / -1; width: 100%; text-align: left; }
  .hold-find { grid-column: 1 / -1; } .hold-find .hold-code { width: 100%; text-align: left; }
  .hold-sug { list-style: none; margin: 0.25rem 0 0; padding: 0; border: 1px solid var(--border); border-radius: 10px; overflow: hidden; background: var(--surface); }
  .hold-sug li { display: flex; align-items: baseline; gap: 0.5rem; padding: 0.6rem 0.75rem; cursor: pointer; } .hold-sug li + li { border-top: 1px solid var(--border); } .hold-sug li:active { background: var(--border); }
  .hold-sug small { color: var(--text-secondary); font-size: var(--fs-xs); }
  .hold-form label { display: grid; gap: 0.15rem; font-size: var(--fs-xs); color: var(--text-secondary); min-width: 0; } .hold-form .cbt-num { width: 100%; min-width: 0; text-align: left; }
  .hold-list { display: grid; gap: 0.5rem; margin: 0 0 0.8rem; } .hold-sum { margin: 0 0 0.3rem; font-size: var(--fs-xs); color: var(--muted); } .hold-head { margin: 0 0 0.5rem; font-size: var(--fs-lg); }
  .ds-legend .lg-m::before { border-top: 3px solid var(--text-primary); } .hold-res .hold-eq { height: 240px; margin-bottom: 0.4rem; } .hold .set-h { margin: 1rem 0 0.4rem; font-size: var(--fs-md); }
  .hold-cmp th, .hold-rows th { text-align: left; font-weight: 500; } .hold-cmp tr.me th { font-weight: 600; }
  .hold-rows td small { display: block; color: var(--muted); font-size: var(--fs-xs); } .hold-sig { white-space: normal !important; min-width: 9rem; font-size: var(--fs-xs); color: var(--text-secondary); }
  .sv-nums { margin: 0.8rem 0; } .sv-nums > div { min-width: 0; } .sv-nums { margin: 0.6rem 0 0; }
  .sv-key { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.2rem 0.6rem; margin: 0 0 0.5rem; }
  .sv-key div { min-width: 0; } .sv-key dt { color: var(--muted); font-size: var(--fs-xs); } .sv-key dd { margin: 0; font-weight: 600; font-variant-numeric: tabular-nums; white-space: nowrap; }
  .sv-key dd small, .quote-grid .lv-cell dd small { font-weight: 400; }
  .sv-key dd small { display: block; line-height: 1.2; }
  @media (max-width: 380px) { .sv-key { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
  .quote-grid { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 0.35rem 0.6rem; margin: 0.45rem 0 0; }
  .quote-grid div { min-width: 0; }
  .quote-grid dt { color: var(--muted); font-size: var(--fs-xs); }
  .quote-grid dd { margin: 0; color: var(--text-primary); font-weight: 600; font-variant-numeric: tabular-nums; }

  /* 筛选器卡片上的"完整图表 · 财报" */
  .card-fin {
    margin-left: 0.6rem; font: inherit; font-size: var(--fs-xs); color: var(--ema);
    background: none; border: none; padding: 0; cursor: pointer; white-space: nowrap;
  }
  .card-fin:hover { text-decoration: underline; }

  /* ---- 完整图表 + 财报 对话框 ---- */
  .dlg.dlg-stock { width: min(1280px, 100%); height: min(94vh, 1000px); height: min(94dvh, 1000px); }
  .dlg-stock .dlg-head { gap: 0.6rem; border-bottom: 1px solid var(--border); padding-bottom: 0.55rem; margin-bottom: 0.5rem; }
  .dlg-stock .dlg-head .sv-head { margin-right: auto; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0; }
  .dlg-stock .dlg-head h3 { flex-shrink: 0; }
  .dlg-stock .dlg-head .card-price { font-size: var(--fs-sm); }
  .dlg-stock .dlg-head .card-price b { font-size: var(--fs-lg); }
  .stock-view { display: flex; flex-direction: column; gap: 0.4rem; }
  .sv-head { font-size: var(--fs-lg); }
  .sv-toolbar { display: flex; align-items: center; gap: 0.4rem; border-bottom: 1px solid var(--border); padding-bottom: 0.3rem; }
  .sv-toolbar .tf-list { flex: 1; }
  .stock-view .chart { height: 400px; }
  .fin { margin-top: 0.8rem; border-top: 1px solid var(--border); padding-top: 0.6rem; }
  .fin-head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.5rem; }
  .fin-head h4 { margin: 0; font-size: var(--fs-lg); }
  .fin-tabs { border-bottom: none; margin: 0; }
  .fc-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 0.6rem 1rem; margin: 0.7rem 0; }
  .fc { min-width: 0; }
  .fc-title { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: 0.4rem; font-size: var(--fs-sm); color: var(--text-secondary); }
  .fc-title .change-up, .fc-title .change-down { font-size: var(--fs-xs); }
  .fc-svg { display: block; width: 100%; height: auto; overflow: visible; }
  .fc-base { stroke: var(--gridline); stroke-width: 1; }
  .fc-hit { fill: transparent; }
  .fc-bar:hover path { opacity: 0.75; }
  .fc-val { font-size: 10px; font-weight: 600; fill: var(--text-primary); font-variant-numeric: tabular-nums; }
  .fc-lbl { font-size: 9px; fill: var(--muted); }
  .fin-table-wrap { overflow-x: auto; }
  .fin-table { width: 100%; border-collapse: collapse; font-size: var(--fs-sm); }
  .fin-table th, .fin-table td { padding: 0.32rem 0.55rem; border-bottom: 1px solid var(--border); white-space: nowrap; }
  .fin-table thead th { color: var(--text-secondary); font-weight: 500; font-size: var(--fs-xs); }
  .fin-table thead th small { display: block; color: var(--muted); font-size: var(--fs-xs); font-weight: 400; }
  .fin-table tbody th, .fin-table thead th:first-child { text-align: left; font-weight: 500; color: var(--text-secondary); }
  .fin-table .num { text-align: right; font-variant-numeric: tabular-nums; }
  .fin-foot a { color: var(--ema); }
  .sv-grid { display: grid; grid-template-columns: minmax(0, 1fr); gap: 0 1.5rem; }
  .sv-chart { min-width: 0; }
  /* 电脑: 左边正方形K线图，右边财报 (鼠标放在右边滚轮 = 滚动对话框，不会被图表吃掉)；下面整排是新闻 */
  @media (min-width: 900px) {
    .sv-grid { grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); align-items: start; }
    .sv-grid .fin { margin-top: 0; border-top: none; padding-top: 0.2rem; }
    .sv-grid .fc-grid { grid-template-columns: 1fr 1fr; }
  }
  .news { margin-top: 1rem; border-top: 1px solid var(--border); padding-top: 0.6rem; }
  .news h4 { margin: 0 0 0.3rem; font-size: var(--fs-lg); }
  .news-list { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); column-gap: 1.5rem; }
  .news-list li { padding: 0.5rem 0; border-bottom: 1px solid var(--border); min-width: 0; }
  .news-list a {
    color: var(--text-primary); text-decoration: none; font-size: var(--fs-md); font-weight: 500; line-height: 1.4;
    display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
  }
  .news-list a:hover { text-decoration: underline; }
  .news-meta { display: block; margin-top: 0.15rem; font-size: var(--fs-xs); color: var(--muted); }
  .news-foot { margin-top: 0.5rem; }
  /* 手机 / 平板 (没有鼠标): 图表和表格右边留一条空白给拇指滑页面 (中间那条细线是提示)，
     不会一滑就点开股票、或者拖到图表的价格轴 */
  @media (hover: none) {
    .chart-wrap { margin-right: 26px; }
    .chart-wrap::after, .table-wrap::after {
      content: ""; position: absolute; top: 0.6rem; bottom: 0.6rem; right: -15px; width: 3px; border-radius: 2px;
      background: var(--border); pointer-events: none;
    }
    .table-wrap { position: relative; margin-right: 22px; }
    .table-wrap::after { right: -13px; }
  }

  @media (max-width: 640px) {
    .chart { height: 300px; }
    .card { padding: 0.75rem 0.7rem 0.85rem; }
    .quote-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    .tb-label, .tb-caret { display: none; }
    .tb-tools { gap: 0; padding-left: 0.2rem; }
    .tf-btn, .tb-btn { padding: 0.28rem 0.42rem; }
    .car-ctrl { top: 0.55rem; right: 0.5rem; }
    .stock-view .chart { height: 300px; }
    .dlg.dlg-stock { height: 92vh; height: 92dvh; }
    .sv-toolbar { align-items: flex-start; }
    .fc-grid { grid-template-columns: 1fr 1fr; gap: 0.5rem 0.8rem; }
    .fc-lbl { font-size: 13px; } /* 小图缩到约 0.7 倍，字要写大一点，实际显示约 9-10px */
    .fc-val { font-size: 14px; }
    .fin-table { font-size: var(--fs-xs); }
    .fin-table th, .fin-table td { padding: 0.3rem 0.3rem; }
    .fin-table thead th small { display: none; } /* 手机上只留 25Q3 / FY2025，四栏才放得下不用横向滑 */
    .card-fin { display: block; margin: 0.2rem 0 0; }
    .card-head { margin-right: 7rem; }
    .tb-menu { position: fixed; left: 0.5rem; right: 0.5rem; top: auto; bottom: 0.5rem; width: auto; max-height: 70vh; max-height: 70dvh; }
  }
"""

MARKET_CSS = """
  /* ---- 标题下面的"盘中 / 已收盘"标签 ---- */
  .updated { display: flex; flex-wrap: wrap; align-items: center; gap: 0.3rem 0.5rem; }
  .mstate {
    display: inline-flex; align-items: center; gap: 0.35rem; padding: 0.1rem 0.55rem; border-radius: 999px; font-size: var(--fs-xs);
    color: var(--text-secondary); border: 1px solid var(--border); background: var(--surface);
  }
  .mstate.live { color: #9a5a00; border-color: color-mix(in srgb, #d08a00 45%, transparent); background: color-mix(in srgb, #d08a00 10%, var(--surface)); }
  .mstate.live::before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: #d08a00; animation: bb-pulse 1.6s ease-in-out infinite; }
  @keyframes bb-pulse { 50% { opacity: 0.3; } }
  .live-badge {
    display: inline-block; margin-left: 0.4rem; padding: 0 0.35rem; border-radius: 4px; vertical-align: middle;
    font-size: var(--fs-xs); font-weight: 600; color: #9a5a00; border: 1px solid color-mix(in srgb, #d08a00 50%, transparent);
  }
  @media (prefers-color-scheme: dark) { .mstate.live, .live-badge { color: #f0b54a; } }

  /* ---- 今日市场: 指数 + 全市场涨跌家数 (手机上两格一排)，下面一条涨跌榜 / 成交额榜 ---- */
  .market h2.section { margin: 1.1rem 0 0.6rem; }
  .mk-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 0.6rem; }
  .mk-idx, .mk-breadth { background: var(--surface); border: 1px solid var(--border); border-radius: 10px; padding: 0.65rem 0.8rem; min-width: 0; }
  .mk-idx { display: grid; grid-template-columns: minmax(0, 1fr) auto; grid-template-areas: "name spark" "last spark" "chg spark"; align-items: center; column-gap: 0.5rem; }
  .mk-name { grid-area: name; font-size: var(--fs-xs); color: var(--text-secondary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .mk-idx b { grid-area: last; font-size: var(--fs-xl); line-height: 1.3; font-variant-numeric: tabular-nums; }
  .mk-idx > span.change-up, .mk-idx > span.change-down, .mk-idx > span.change-neutral { grid-area: chg; font-size: var(--fs-xs); font-variant-numeric: tabular-nums; white-space: nowrap; }
  .mk-spark { grid-area: spark; width: 84px; }
  .mk-spark .spark { width: 84px; height: 34px; }
  .mk-bar { display: flex; gap: 2px; height: 8px; border-radius: 999px; overflow: hidden; background: var(--page); }
  .mk-bar span { display: block; min-width: 2px; }
  .mk-bar .up { background: var(--up); }
  .mk-bar .flat { background: var(--muted); opacity: 0.45; }
  .mk-bar .down { background: var(--down); }
  .mk-counts { display: flex; justify-content: space-between; margin-top: 0.45rem; font-size: var(--fs-sm); font-variant-numeric: tabular-nums; }
  .mk-note { margin: 0.4rem 0 0; font-size: var(--fs-xs); color: var(--muted); line-height: 1.5; }
  .mk-breadth .mk-note span { display: block; }
  .mk-movers { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.6rem; margin-top: 0.7rem; }
  .mk-group { min-width: 0; }
  .mk-group h4 { margin: 0 0 0.35rem; font-size: var(--fs-xs); font-weight: 500; color: var(--text-secondary); }
  .mk-group > div { display: flex; flex-wrap: wrap; gap: 0.35rem; }
  .pool-new { font-size: var(--fs-xs); color: #b7791f; border: 1px solid currentColor; border-radius: 999px; padding: 0 0.4rem; margin-left: 0.3rem; white-space: nowrap; }
  .dl-new { font-size: var(--fs-xs); color: #b7791f; margin-left: 0.4rem; }
  /* 策略回测 11/10 改版：上面 4 个数字 + 模拟账户一行一笔；中文模式不显示英文小字 (英文模式由 i18n 换成英文) */
  .bt-kpi { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.5rem; margin: 0.6rem 0 0.8rem; }
  .bt-kpi > div { border: 1px solid var(--border); border-radius: 10px; padding: 0.55rem 0.7rem; display: grid; gap: 0.1rem; min-width: 0; }
  .bt-kpi dt { font-size: var(--fs-xs); color: var(--text-secondary); margin: 0; } .bt-kpi dd { margin: 0; font-size: var(--fs-xl); font-weight: 600; font-variant-numeric: tabular-nums; }
  .bt-kpi small { font-size: var(--fs-xs); color: var(--muted); }
  .pp-kpi { margin: 0.2rem 0 0.4rem; font-size: var(--fs-sm); color: var(--text-secondary); } .pp-kpi b { font-weight: 600; }
  .pp-from { font-size: var(--fs-xs); color: var(--muted); font-weight: 400; margin-left: 0.3rem; }
  .pp-list { list-style: none; margin: 0; padding: 0; display: grid; }
  .pp-list li { display: grid; grid-template-columns: minmax(0, 1fr) auto; grid-template-areas: "nm ret" "mid ret"; gap: 0.15rem 0.6rem; padding: 0.55rem 0; border-top: 1px solid var(--border); cursor: pointer; }
  .pp-nm { grid-area: nm; display: flex; gap: 0.4rem; align-items: baseline; min-width: 0; } .pp-nm small { color: var(--muted); font-size: var(--fs-xs); }
  .pp-mid { grid-area: mid; display: flex; gap: 0.5rem; align-items: center; flex-wrap: wrap; } .pp-mid small { color: var(--text-secondary); font-size: var(--fs-xs); font-variant-numeric: tabular-nums; }
  .pp-ret { grid-area: ret; text-align: right; font-weight: 600; font-variant-numeric: tabular-nums; align-self: center; } .pp-ret small { display: block; font-weight: 400; font-size: var(--fs-xs); color: var(--muted); }
  .bt .bt-every { display: flex; flex-wrap: wrap; gap: 0.2rem 0.6rem; align-items: baseline; font-size: var(--fs-sm); margin: 0.35rem 0; }
  html:not([data-lang="en"]) .bt h5 > small, html:not([data-lang="en"]) .bt dt > i, html:not([data-lang="en"]) .bt-head h4 > i,
  html:not([data-lang="en"]) .bt-win tbody th > small { display: none; }
  .news-digest { margin: 0.2rem 0 0.4rem; font-size: var(--fs-sm); color: var(--text-secondary); line-height: 1.5; }
  .news-digest b { font-weight: 600; color: var(--text-primary); margin-right: 0.3rem; font-size: var(--fs-xs); }
  html:not([data-lang="en"]) .news-digest .nd-en, html[data-lang="en"] .news-digest .nd-zh:has(+ .nd-en) { display: none; }
  .mk-changes { margin-top: 0.4rem; } .mk-chip-off { cursor: default; opacity: 0.75; }
  .mk-chip {
    font: inherit; display: inline-flex; align-items: baseline; gap: 0.4rem; padding: 0.32rem 0.6rem; border-radius: 8px; cursor: pointer;
    border: 1px solid var(--border); background: var(--surface); color: var(--text-primary); font-size: var(--fs-sm); white-space: nowrap;
  }
  .mk-chip:hover { border-color: color-mix(in srgb, var(--text-primary) 30%, transparent); }
  .mk-chip span { font-size: var(--fs-xs); font-variant-numeric: tabular-nums; }
  .mk-val { color: var(--text-secondary); font-weight: 500; }

  /* ---- 策略回测 (后台信号下面) ---- */
  .bt { background: var(--surface); border: 1px solid var(--border); border-radius: 10px; padding: 0.75rem 0.9rem 0.8rem; margin: 0 0 0.9rem; }
  .bt-head { display: flex; flex-wrap: wrap; align-items: center; gap: 0.2rem 0.6rem; }
  .bt-head h4 { margin: 0; font-size: var(--fs-md); }
  .bt-sub { font-size: var(--fs-xs); color: var(--muted); }
  .bt-tiles { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.5rem; margin: 0.6rem 0 0; }
  .bt-tiles > div, .bt-risk > div { background: var(--page); border-radius: 8px; padding: 0.5rem 0.65rem; min-width: 0; }
  .bt-tiles dt, .bt-risk dt { font-size: var(--fs-xs); color: var(--text-secondary); }
  .bt-tiles dd { margin: 0.1rem 0 0; font-size: var(--fs-xl); font-weight: 600; font-variant-numeric: tabular-nums; }
  .bt-tiles small, .bt-risk small { display: block; margin-top: 0.1rem; font-size: var(--fs-xs); line-height: 1.35; color: var(--muted); overflow-wrap: anywhere; }
  /* 10 日平均 / 基准 / 超额: 一排三个小数字 */
  /* 模拟账户 (从开始日起真的买进的) + 策略整体 (每个信号都买) */
  .bt-paper { margin: 0.4rem 0 0.9rem; padding: 0.6rem 0.75rem; border: 1px solid color-mix(in srgb, var(--ema) 40%, var(--border)); border-radius: 10px; }
  .bt-paper h5 { margin-top: 0; }
  .bt-paper-kpi { display: flex; flex-wrap: wrap; gap: 0.3rem 1rem; margin: 0 0 0.5rem; font-size: var(--fs-sm); color: var(--text-secondary); }
  .bt-paper-kpi b { color: var(--text-primary); font-variant-numeric: tabular-nums; }
  .bt-paper td small { display: block; color: var(--muted); font-size: var(--fs-xs); }
  .cbt-sim { margin: 0.5rem 0 1rem; padding: 0.6rem 0.75rem; border: 1px solid color-mix(in srgb, var(--ema) 40%, var(--border)); border-radius: 10px; }
  .cbt-sim h5 { margin: 0 0 0.45rem; font-size: var(--fs-md); } .cbt-sim h5 small { color: var(--muted); font-weight: 400; font-size: var(--fs-xs); margin-left: 0.3rem; }
  .cbt-sim-ctl, .cbt-sim-picks { display: flex; flex-wrap: wrap; align-items: center; gap: 0.35rem 0.5rem; margin: 0 0 0.45rem; font-size: var(--fs-sm); color: var(--text-secondary); }
  .dlg .cbt-sim-ctl label { display: inline-flex; flex-direction: row; align-items: center; gap: 0.35rem; font-size: var(--fs-sm); }
  .cbt-sim .cbt-date { width: 9.2rem; text-align: left; }
  .cbt-simq { font-size: var(--fs-xs); padding: 0.2rem 0.55rem; }
  .cbt-simq.on { border-color: var(--ema); color: var(--text-primary); }
  .cbt-pickchip { display: inline-flex; align-items: center; gap: 0.25rem; padding: 0.1rem 0.25rem 0.1rem 0.55rem; border-radius: 999px;
    background: color-mix(in srgb, var(--ema) 14%, transparent); color: var(--text-primary); font-size: var(--fs-xs); }
  .cbt-pickchip button { font: inherit; border: 0; background: none; color: var(--muted); cursor: pointer; padding: 0 0.2rem; font-size: var(--fs-md); line-height: 1; }
  .cbt-pick { font-style: normal; font-size: var(--fs-xs); font-weight: 600; color: var(--ema); border: 1px solid currentColor; border-radius: 999px; padding: 0 0.3rem; margin-left: 0.2rem; }
  .cbt-acct td small { display: block; color: var(--muted); font-size: var(--fs-xs); }
  .cbt-acct tr.has-plan td { border-bottom: 0; }
  .cbt-acct tr.cbt-plan td { white-space: normal; padding-top: 0; font-size: var(--fs-xs); color: var(--text-secondary); cursor: default; }
  .cbt-acct tr.cbt-plan i { font-style: normal; color: var(--muted); margin: 0 0.35rem; }
  .cbt-acct tr.cbt-plan:hover { background: none; }
  /* 模拟账户自选股票：买入日 / 价钱 / 停损 / 目标 / 怎么卖 / 备注 */
  .cbt-pks { display: grid; gap: 0.5rem; margin: 0 0 0.5rem; }
  .cbt-pk { padding: 0.5rem 0.6rem; border: 1px solid var(--border); border-radius: 8px; background: var(--page); font-size: var(--fs-xs); }
  .cbt-pk-h { display: flex; align-items: baseline; gap: 0.4rem; margin: 0 0 0.4rem; }
  .cbt-pk-h small { color: var(--muted); font-size: var(--fs-xs); }
  .cbt-pk-rr { margin-left: auto; font-size: var(--fs-xs); font-weight: 600; font-variant-numeric: tabular-nums; color: var(--text-secondary); }
  .cbt-pk-rr.good { color: var(--up); } .cbt-pk-rr.bad { color: var(--down); }
  .cbt-pk-del { font: inherit; border: 0; background: none; color: var(--muted); cursor: pointer; padding: 0 0.15rem; font-size: var(--fs-lg); line-height: 1; }
  .cbt-pk-g { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.35rem 0.5rem; }
  .dlg .cbt-pk-g label, .dlg .cbt-pk-mode { display: flex; flex-direction: column; gap: 0.15rem; font-size: var(--fs-xs); color: var(--text-secondary); min-width: 0; }
  .cbt-pk-g .cbt-num { width: 100%; min-width: 0; text-align: left; }
  .cbt-pk-sum { display: flex; gap: 0.8rem; margin: 0.35rem 0; font-size: var(--fs-xs); color: var(--muted); font-variant-numeric: tabular-nums; }
  .dlg .cbt-pk-mode { margin: 0 0 0.35rem; }
  .cbt-pk-mode .cbt-num.cbt-wide { width: 100%; text-align: left; }
  .cbt-pk-note { display: block; width: 100%; box-sizing: border-box; margin: 0.3rem 0 0; padding: 0.35rem 0.5rem; font: inherit; font-size: 16px;
    color: var(--text-primary); background: var(--surface); border: 1px solid var(--border); border-radius: 6px; }
  @media (max-width: 640px) { .cbt-pk-g { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
  .bt-every { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0.2rem 0.6rem; margin: 0.6rem 0 0; font-size: var(--fs-sm); color: var(--text-secondary); }
  .bt-every small { color: var(--muted); font-size: var(--fs-xs); }
  .bt-every b { font-variant-numeric: tabular-nums; }
  .bt-vs { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.4rem; margin: 0.6rem 0 0; padding: 0.5rem 0.7rem;
    background: var(--page); border-radius: 8px; }
  .bt-vs span { display: block; font-size: var(--fs-xs); color: var(--text-secondary); }
  .bt-vs b { font-size: var(--fs-lg); font-variant-numeric: tabular-nums; }
  .bt-chips { display: flex; flex-wrap: wrap; gap: 0.35rem; }
  .bt-recent:not(.all) tbody tr:nth-child(n+11) { display: none; }
  .bt-all { margin-top: 0.5rem; }
  .bt-chip { font-size: var(--fs-xs); padding: 0.18rem 0.55rem; border: 1px solid var(--border); border-radius: 999px; color: var(--text-secondary); }
  .bt-chip b { color: var(--text-primary); margin-left: 0.15rem; font-variant-numeric: tabular-nums; }
  .bt-more { margin-top: 0.6rem; border-top: 1px solid var(--border); padding-top: 0.55rem; }
  .bt-more summary { cursor: pointer; font-size: var(--fs-sm); font-weight: 500; color: var(--text-primary); }
  .bt-more h5 { margin: 1rem 0 0.4rem; font-size: var(--fs-sm); }
  .bt-more h5 small { font-weight: 400; color: var(--muted); }
  .bt-table-wrap { overflow-x: auto; }
  .bt-table { width: 100%; border-collapse: collapse; font-size: var(--fs-xs); }
  .bt-table th, .bt-table td { padding: 0.38rem 0.5rem; border-bottom: 1px solid var(--border); white-space: nowrap; text-align: left; }
  .bt-table thead th { font-weight: 500; color: var(--text-secondary); font-size: var(--fs-xs); }
  .bt-table .num { text-align: right; font-variant-numeric: tabular-nums; }
  .bt-table tbody th { font-weight: 500; }
  .bt-recent tbody tr { cursor: pointer; }
  .bt-recent tbody tr:hover { background: var(--page); }
  .bt-recent tbody tr:focus-visible { outline: 2px solid var(--ema); outline-offset: -2px; }
  .bt-recent small { color: var(--muted); font-size: var(--fs-xs); }
  .bt-st { font-size: var(--fs-xs); padding: 0 0.35rem; border-radius: 4px; border: 1px solid var(--border); color: var(--text-secondary); white-space: nowrap; }
  .bt-st.open { color: var(--ema); border-color: color-mix(in srgb, var(--ema) 45%, transparent); }
  .bt-risk { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.45rem; margin: 0; }
  .bt-risk dd { margin: 0.1rem 0 0; font-size: var(--fs-lg); font-weight: 600; font-variant-numeric: tabular-nums; }
  .bt-dist { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 0.4rem; height: 130px; }
  .bt-bin { display: flex; flex-direction: column; align-items: center; gap: 0.2rem; min-width: 0; font-size: var(--fs-xs); font-variant-numeric: tabular-nums; }
  .bt-bin-track { flex: 1; width: 72%; display: flex; align-items: flex-end; }
  .bt-bin-bar { display: block; width: 100%; min-height: 2px; border-radius: 4px 4px 0 0; }
  .bt-bin.neg .bt-bin-bar { background: var(--down); }
  .bt-bin.pos .bt-bin-bar { background: var(--up); }
  .bt-bin small { color: var(--muted); font-size: var(--fs-xs); white-space: nowrap; }
  .bt-head h4 i, .bt-tiles dt i, .bt-risk dt i, .cbt h4 i { font-style: normal; font-weight: 400; color: var(--muted); font-size: var(--fs-xs); }
  .bt-custom { padding: 0.28rem 0.65rem; font-size: var(--fs-xs); margin-left: auto; }
  .bt-win { margin-top: 0.4rem; }
  .bt-win thead th b { display: block; color: var(--text-primary); font-weight: 600; font-size: var(--fs-xs); }
  .bt-win th small, .bt-win td small { display: block; font-size: var(--fs-xs); color: var(--muted); font-weight: 400; }
  .bt-win tbody td { font-size: var(--fs-md); font-weight: 600; }
  .bt-win tbody td small { font-weight: 400; }
  /* 自定义回测对话框 */
  .dlg.dlg-cbt { width: min(840px, 100%); }
  .cbt-sec { border: 1px solid var(--border); border-radius: 10px; padding: 0.6rem 0.75rem 0.7rem; margin: 0 0 0.7rem; }
  .cbt h4 { margin: 0 0 0.5rem; font-size: var(--fs-md); }
  .cbt h4 small { font-weight: 400; color: var(--muted); font-size: var(--fs-xs); margin-left: 0.3rem; }
  .cbt-src { width: 100%; font: inherit; font-size: var(--fs-md); padding: 0.45rem 0.55rem; border-radius: 8px; border: 1px solid var(--border);
    background: var(--surface); color: var(--text-primary); }
  .cbt-rules { margin: 0.55rem 0 0; }
  .cbt-edit { margin-top: 0.55rem; }
  .cbt-exits { display: grid; margin-bottom: 0.55rem; }
  .cbt-srcrow { display: flex; gap: 0.4rem; align-items: center; }
  .cbt-srcrow .cbt-src { flex: 1; min-width: 0; }
  .cbt-strat { list-style: none; width: 100%; margin: 0.35rem 0 0.1rem; font-size: var(--fs-xs); font-weight: 600; color: var(--text-secondary); }
  .cbt-strat:first-child { margin-top: 0; }
  .cbt-strat small { font-weight: 400; color: var(--muted); }
  .cbt-setmode { margin: 0 0 0.5rem; }
  .rn-form label { display: grid; gap: 0.35rem; font-size: var(--fs-sm); color: var(--text-secondary); }
  .rn-input { font: inherit; font-size: 16px; padding: 0.5rem 0.6rem; border: 1px solid var(--border); border-radius: 8px; background: var(--surface); color: var(--text-primary); }
  .dlg.dlg-rename { width: min(380px, 100%); }
  /* 离场规则分组小标题：止损 / 止盈 / 趋势 · 时间 / 成本 · 金额 */
  .cbt-xh { margin: 0.7rem 0 0; font-size: var(--fs-xs); font-weight: 600; color: var(--text-secondary); }
  .cbt-xh:first-child { margin-top: 0.1rem; }
  .cbt-xh i { font-style: normal; font-weight: 400; color: var(--muted); margin-left: 0.2rem; }
  .cbt-combo { justify-content: flex-start; } .cbt-combo label { display: inline-flex; align-items: center; gap: 0.3rem; }
  .cbt-health { margin: 0 0 0.3rem; padding: 0; list-style: none; counter-reset: hc; font-size: var(--fs-sm); }
  .cbt-health li { display: flex; align-items: center; justify-content: space-between; gap: 0.4rem; padding: 0.15rem 0; counter-increment: hc; }
  .cbt-health li::before { content: counter(hc); flex: none; width: 1.1rem; color: var(--muted); font-size: var(--fs-xs); }
  .cbt-health li > label { margin-right: auto; }
  .cbt-health .cbt-p { display: inline-flex; align-items: center; gap: 0.25rem; white-space: nowrap; flex: none; }
  .cbt-health .cbt-num { width: 3.8rem; }
  .dlg .cbt-health label { display: inline-flex; align-items: center; gap: 0.3rem; flex-direction: row; }
  .cbt-x { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.3rem 0.8rem; padding: 0.5rem 0;
    border-bottom: 1px solid var(--border); font-size: var(--fs-sm); }
  .dlg .cbt-x label, .dlg label.cbt-x { display: flex; flex-direction: row; align-items: center; gap: 0.55rem; cursor: pointer;
    font-size: var(--fs-sm); color: var(--text-primary); }
  .dlg label.cbt-x { justify-content: flex-start; }
  .cbt-x input[type=checkbox] { width: 1.1rem; height: 1.1rem; margin: 0; accent-color: var(--ema); flex: none; }
  .cbt-x i { font-style: normal; color: var(--muted); font-size: var(--fs-xs); }
  .cbt-x small { display: block; color: var(--muted); font-size: var(--fs-xs); }
  .cbt-cost > span:first-child { padding-left: 1.65rem; }
  .cbt-p { display: inline-flex; align-items: center; flex-wrap: wrap; gap: 0.3rem; color: var(--text-secondary); font-size: var(--fs-xs); }
  .cbt-num { width: 4.4rem; font: inherit; font-size: var(--fs-md); padding: 0.28rem 0.4rem; border: 1px solid var(--border); border-radius: 6px;
    background: var(--surface); color: var(--text-primary); text-align: right; font-variant-numeric: tabular-nums; }
  .cbt-num.cbt-wide { width: 6.4rem; }
  .cbt-warn { color: var(--down); font-size: var(--fs-xs); margin: 0 0 0.5rem; }
  .cbt-res { transition: opacity 0.15s; }
  .cbt-res.busy { opacity: 0.5; }
  .cbt-sum { font-size: var(--fs-md); margin: 0 0 0.2rem; }
  .cbt-sum small { color: var(--muted); font-size: var(--fs-xs); }
  .cbt-set { border: 1px solid color-mix(in srgb, var(--ema) 45%, var(--border)); border-radius: 10px; padding: 0.6rem 0.75rem; margin-top: 0.8rem; }
  .cbt-steps { margin: 0 0 0.55rem; padding-left: 1.2rem; font-size: var(--fs-sm); line-height: 1.75; }
  .cbt-steps a.sp-btn { display: inline-block; text-decoration: none; margin: 0.15rem 0; }
  .cbt-json { margin: 0 0 0.5rem; padding: 0.5rem 0.6rem; max-height: 16rem; overflow: auto; border: 1px solid var(--border); border-radius: 8px;
    background: var(--page); color: var(--text-primary); font: 0.72rem/1.55 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    white-space: pre-wrap; word-break: break-all; -webkit-user-select: all; user-select: all; }
  /* 自定义回测: 下面的页签 (总览 / 分类 / 追溯 / 图表) + 各页内容 */
  .dlg-cbt .dlg-foot { gap: 0.5rem; }
  .cbt-tabs, .cbt-seg { display: inline-flex; gap: 0.15rem; padding: 0.2rem; border-radius: 10px; background: var(--page); border: 1px solid var(--border); }
  .cbt-seg { flex-wrap: wrap; margin: 0 0 0.6rem; }
  .cbt-tabs [role="tab"], .cbt-seg [role="tab"] {
    font: inherit; font-size: var(--fs-sm); padding: 0.35rem 0.62rem; border: 0; border-radius: 8px; background: transparent;
    color: var(--text-secondary); cursor: pointer; white-space: nowrap;
  }
  .cbt-tabs [role="tab"][aria-selected="true"], .cbt-seg [role="tab"][aria-selected="true"] {
    background: var(--surface); color: var(--text-primary); font-weight: 600; box-shadow: 0 1px 2px rgba(0, 0, 0, 0.14);
  }
  .cbt-seg small { color: var(--muted); margin-left: 0.15rem; font-weight: 400; }
  .cbt-vsum { font-size: var(--fs-sm); color: var(--text-secondary); margin: 0 0 0.6rem; }
  /* 每笔信号日命中了哪几条条件 (①②③ 亮 = 成立) + 按条件满足方式分页的滚动卡片 */
  .cbt-rm { display: inline-flex; gap: 0.1rem; margin-left: 0.3rem; vertical-align: middle; }
  .cbt-rm i, .cbt-rm-legend i { font-style: normal; font-size: var(--fs-xs); line-height: 1; }
  .cbt-rm i.on, .cbt-rm-legend i.on { color: var(--ema); font-weight: 600; }
  .cbt-rm i.off { color: var(--muted); opacity: 0.45; }
  .cbt-rm-legend { display: flex; flex-wrap: wrap; gap: 0.25rem 0.8rem; font-size: var(--fs-xs); color: var(--text-secondary); margin: 0 0 0.5rem; }
  .cbt-rm-legend i { margin-right: 0.2rem; }
  .cbt-rollbox { margin: 0.4rem 0 1rem; }
  .cbt-roll-h { font-size: var(--fs-md); margin: 0 0 0.35rem; }
  .cbt-roll-h small { color: var(--muted); font-weight: 400; font-size: var(--fs-xs); margin-left: 0.3rem; }
  .cbt-roll-nav { display: flex; flex-wrap: nowrap; overflow-x: auto; max-width: 100%; scrollbar-width: none; }
  .cbt-roll-nav::-webkit-scrollbar { display: none; }
  .cbt-roll { display: flex; gap: 0.6rem; overflow-x: auto; scroll-snap-type: x mandatory; overscroll-behavior-x: contain;
    -webkit-overflow-scrolling: touch; scrollbar-width: thin; padding-bottom: 0.3rem; }
  .cbt-card { flex: 0 0 100%; scroll-snap-align: start; box-sizing: border-box; min-width: 0; border: 1px solid var(--border);
    border-radius: 12px; padding: 0.65rem 0.75rem; background: var(--surface); }
  .cbt-card.cur { border-color: color-mix(in srgb, var(--ema) 60%, var(--border)); }
  .cbt-card h5 { margin: 0; font-size: var(--fs-md); }
  .cbt-card h5 em { font-style: normal; font-size: var(--fs-xs); font-weight: 600; color: var(--ema); border: 1px solid currentColor;
    border-radius: 999px; padding: 0 0.4rem; margin-left: 0.3rem; vertical-align: middle; }
  .cbt-card-sub { margin: 0.15rem 0 0.5rem; font-size: var(--fs-xs); color: var(--text-secondary); }
  .cbt-kpis { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 0.3rem; margin: 0 0 0.55rem; }
  .cbt-kpis div { background: var(--page); border-radius: 8px; padding: 0.35rem 0.4rem; min-width: 0; }
  .cbt-kpis span { display: block; font-size: var(--fs-xs); color: var(--muted); }
  .cbt-kpis b { display: block; font-size: var(--fs-sm); font-variant-numeric: tabular-nums; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .cbt-kpis small { display: block; font-size: var(--fs-xs); color: var(--muted); font-weight: 400; }
  .cbt-card:not(.all) .cbt-ctable tr.more { display: none; }
  .cbt-ctable tbody tr { cursor: pointer; }
  .cbt-ctable tbody tr:hover { background: var(--page); }
  .cbt-ctable td small { display: block; color: var(--muted); font-size: var(--fs-xs); }
  .cbt-ctable .cbt-open { color: var(--ema); }
  @media (max-width: 640px) { .cbt-kpis { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
  .cbt-vsum b { color: var(--text-primary); }
  .cbt-log-bar { display: flex; align-items: flex-start; justify-content: space-between; gap: 0.5rem; }
  .cbt-log-bar .cbt-seg { margin-bottom: 0.5rem; }
  .dlg .cbt-dl { padding: 0.3rem 0.65rem; font-size: var(--fs-xs); white-space: nowrap; }
  .cbt-log td small, .cbt-gtable th small, .cbt-gtable td small { display: block; font-size: var(--fs-xs); color: var(--muted); font-weight: 400; }
  .cbt-log tbody tr, .cbt-gtable tbody tr[data-code] { cursor: pointer; }
  .cbt-log tbody tr:hover, .cbt-gtable tbody tr[data-code]:hover { background: var(--page); }
  .cbt-log tbody tr:focus-visible, .cbt-gtable tbody tr:focus-visible { outline: 2px solid var(--ema); outline-offset: -2px; }
  .cbt-more { margin-top: 0.5rem; }
  .cbt-chart-head { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; margin: 0.3rem 0 0.2rem; }
  .cbt-chart-head h4 { margin: 0; font-size: var(--fs-md); }
  .cbt-chart-head h4 i { font-style: normal; font-weight: 400; color: var(--muted); font-size: var(--fs-xs); }
  .cbt-readout { margin: 0 0 0.3rem; font-size: var(--fs-xs); color: var(--text-secondary); min-height: 1.4em; font-variant-numeric: tabular-nums; }
  .cbt-readout b { font-size: var(--fs-lg); margin-right: 0.35rem; }
  .cbt-eq { width: 100%; height: 280px; margin-bottom: 1.1rem; }
  .cbt-mo { width: 100%; }
  /* 回测图表页 (结果 → 过程 → 原因) */
  .ds-head { display: grid; gap: 0.1rem; margin: 0 0 0.6rem; } .ds-head span { font-size: var(--fs-xs); color: var(--muted); }
  .ds-kpis { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.6rem 0.8rem; margin: 0 0 0.6rem; }
  .ds-kpi dt { font-size: var(--fs-xs); color: var(--text-secondary); } .ds-kpi dd { margin: 0.05rem 0; font-size: var(--fs-xl); font-weight: 600; font-variant-numeric: tabular-nums; }
  .ds-kpi small { display: block; font-size: var(--fs-xs); color: var(--muted); } .ds-warn { color: var(--ema); font-weight: 600; }
  .ds-note { margin: 0.3rem 0 0.9rem; font-size: var(--fs-xs); color: var(--text-secondary); }
  .ds-legend { display: flex; flex-wrap: wrap; gap: 0.2rem 0.9rem; margin: 0.3rem 0 0.4rem; font-size: var(--fs-xs); color: var(--muted); }
  .ds-legend span::before { content: ""; display: inline-block; width: 1.2rem; height: 0; margin-right: 0.3rem; vertical-align: middle; border-top: 2px solid var(--ema); }
  .ds-legend .lg-f::before { border-top-width: 3px; } .ds-legend .lg-b::before { border-top: 1px dashed var(--text-secondary); }
  .ds-rob td small { display: block; color: var(--muted); font-size: var(--fs-xs); } .ds-rob th { font-weight: 500; text-align: left; }
  .ds-tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(5.2rem, 1fr)); gap: 0.35rem; margin: 0 0 1rem; }
  .ds-tiles div { display: grid; padding: 0.4rem 0.5rem; border-radius: 8px; text-align: center; }
  .ds-tiles span, .ds-tiles small { font-size: var(--fs-xs); color: var(--text-secondary); } .ds-tiles b { font-size: var(--fs-lg); font-variant-numeric: tabular-nums; }
  .ds-hist-svg .mo-val { font-size: 12px; fill: var(--text-secondary); } .ds-hist-svg .mo-lbl { font-size: 12px; fill: var(--muted); }
  .ds-hist-svg { display: block; overflow: visible; margin: 0 0 1rem; } .ds-hist-svg .mo-zero { stroke: var(--text-secondary); }
  .ds-old { margin: 0.8rem 0; font-size: var(--fs-sm); } .ds-old summary { cursor: pointer; color: var(--text-secondary); }
  .cbt-eq-old { height: 220px; }
  .cbt-mo-svg { display: block; overflow: visible; }
  .cbt-mo-svg .mo-zero { stroke: var(--gridline); stroke-width: 1; }
  .cbt-mo-svg path.up { fill: var(--up); }
  .cbt-mo-svg path.down { fill: var(--down); }
  .cbt-mo-svg .mo-val { font-size: 12px; fill: var(--text-secondary); font-variant-numeric: tabular-nums; }
  .cbt-mo-svg .mo-lbl { font-size: 12px; fill: var(--muted); }
  .info-btn {
    font: inherit; width: 1.5rem; height: 1.5rem; flex: 0 0 auto; display: inline-grid; place-items: center; padding: 0; cursor: pointer;
    border-radius: 50%; border: 1px solid var(--border); background: var(--surface); color: var(--text-secondary); font-size: var(--fs-sm); line-height: 1;
  }
  .info-btn:hover { color: var(--text-primary); border-color: color-mix(in srgb, var(--text-primary) 30%, transparent); }
  .info-btn[aria-expanded="true"] { color: var(--surface); background: var(--text-primary); border-color: var(--text-primary); }
  /* 标题旁边的 ⓘ: 小一号、跟文字同一行 */
  p .info-btn { width: 1.15rem; height: 1.15rem; font-size: var(--fs-xs); margin-left: 0.3rem; vertical-align: 0.1em; }
  h2 .info-btn, h3 .info-btn, h4 .info-btn, h5 .info-btn, .sp-title .info-btn { width: 1.25rem; height: 1.25rem; font-size: var(--fs-xs); margin-left: 0.35rem; vertical-align: 0.12em; font-weight: 400; }
  /* 点一下看说明的名称 / 数字格子 (虚线底) */
  .has-tip { cursor: help; }
  .has-tip .tl, .quote-grid .has-tip > dt { text-decoration: underline dotted color-mix(in srgb, var(--text-secondary) 60%, transparent); text-underline-offset: 3px; }
  .has-tip:focus-visible { outline: 2px solid var(--ema); outline-offset: 2px; border-radius: 4px; }
  /* ⓘ 说明气泡 */
  .tip-pop {
    position: fixed; z-index: 65; width: min(320px, calc(100vw - 24px)); box-sizing: border-box; padding: 0.7rem 0.85rem 0.6rem;
    background: var(--surface); color: var(--text-primary); border: 1px solid var(--border); border-radius: 12px;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.18); font-size: var(--fs-sm); line-height: 1.65;
  }
  .tip-body { max-height: calc(100vh - 48px); overflow-y: auto; }
  .tip-pop::before {
    content: ""; position: absolute; top: -6px; left: calc(var(--caret, 50%) - 6px); width: 10px; height: 10px; transform: rotate(45deg);
    background: var(--surface); border-left: 1px solid var(--border); border-top: 1px solid var(--border);
  }
  .tip-pop.above::before { top: auto; bottom: -6px; transform: rotate(225deg); }
  .tip-pop.no-caret::before { display: none; }
  .tip-pop b { display: block; font-size: var(--fs-md); margin-bottom: 0.15rem; }
  .tip-pop p { margin: 0 0 0.35rem; color: var(--text-secondary); }
  .tip-pop .tip-extra { color: var(--text-primary); }
  .tip-more { font: inherit; font-size: var(--fs-xs); padding: 0; border: 0; background: none; color: var(--ema); cursor: pointer; }

  /* ---- 公司公告栏 ---- */
  .ann-filter { display: flex; gap: 0.35rem; overflow-x: auto; scrollbar-width: none; padding: 0 0 0.15rem; margin: 0 0 0.55rem; }
  .ann-filter::-webkit-scrollbar { display: none; }
  .ann-chip {
    font: inherit; font-size: var(--fs-xs); line-height: 1; padding: 0.42rem 0.7rem; border-radius: 999px; cursor: pointer; white-space: nowrap;
    color: var(--text-secondary); background: var(--surface); border: 1px solid var(--border);
  }
  .ann-chip small { color: var(--muted); margin-left: 0.15rem; }
  .ann-chip[aria-pressed="true"] { color: var(--surface); background: var(--text-primary); border-color: var(--text-primary); }
  .ann-chip[aria-pressed="true"] small { color: inherit; opacity: 0.7; }
  .ann-board { list-style: none; margin: 0; padding: 0; background: var(--surface); border: 1px solid var(--border); border-radius: 10px; overflow: hidden; }
  .ann-item {
    display: grid; grid-template-columns: 2.8rem auto auto minmax(0, 1fr); align-items: baseline; gap: 0.2rem 0.6rem;
    padding: 0.6rem 0.8rem; border-bottom: 1px solid var(--border); font-size: var(--fs-md);
  }
  .ann-item:last-child { border-bottom: none; }
  .ann-item time, .ann-list time { color: var(--muted); font-size: var(--fs-xs); font-variant-numeric: tabular-nums; white-space: nowrap; }
  .ann-stock { font: inherit; font-weight: 600; padding: 0; border: none; background: none; color: var(--text-primary); cursor: pointer; white-space: nowrap; }
  .ann-stock:hover { text-decoration: underline; }
  .ann-stock.sig::after { content: "信号"; margin-left: 0.3rem; font-size: var(--fs-xs); font-weight: 500; color: var(--ema); border: 1px solid currentColor; border-radius: 3px; padding: 0 0.2rem; vertical-align: 1px; }
  .ann-cat { font-size: var(--fs-xs); color: var(--text-secondary); border: 1px solid var(--border); border-radius: 4px; padding: 0 0.3rem; white-space: nowrap; }
  .ann-item a, .ann-list a { color: var(--text-primary); text-decoration: none; line-height: 1.45; min-width: 0; overflow-wrap: anywhere; }
  .ann-item a:hover, .ann-list a:hover { text-decoration: underline; }
  .ann-more { margin-top: 0.5rem; }
  @media (max-width: 640px) {
    .ann-item { grid-template-columns: auto auto minmax(0, 1fr); padding: 0.55rem 0.7rem; }
    .ann-item a { grid-column: 1 / -1; }
    .ann-cat { justify-self: end; }
    .mk-row { grid-template-columns: 1fr 1fr; gap: 0.5rem; }
    .mk-idx { grid-template-columns: minmax(0, 1fr); grid-template-areas: "name" "last" "chg" "spark"; }
    .mk-idx b { font-size: var(--fs-lg); }
    .mk-spark, .mk-spark .spark { width: 100%; }
    .mk-spark .spark { height: 26px; }
    .mk-breadth { padding: 0.6rem 0.7rem; }
    .mk-row > .mk-breadth:only-child, .mk-row > .mk-breadth:nth-child(odd):last-child { grid-column: 1 / -1; }
    /* 涨幅榜 / 跌幅榜 / 成交额: 手机上每个榜一行 (标题在左，股票可以左右滑) */
    .mk-movers { grid-template-columns: 1fr; gap: 0.4rem; }
    .mk-group { display: grid; grid-template-columns: 3.2rem minmax(0, 1fr); align-items: center; }
    .mk-group h4 { margin: 0; }
    .mk-group > div { flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; padding: 1px 0;
      -webkit-mask-image: linear-gradient(90deg, #000 88%, transparent); mask-image: linear-gradient(90deg, #000 88%, transparent); }
    .mk-group > div::-webkit-scrollbar { display: none; }
    .bt { padding: 0.7rem 0.75rem; }
    .bt-tiles, .bt-risk { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .bt-dist { height: 110px; gap: 0.25rem; }
    .bt-table { font-size: var(--fs-xs); }
    .bt-table th, .bt-table td { padding: 0.34rem 0.3rem; }
    .bt-table thead th { white-space: normal; line-height: 1.25; vertical-align: bottom; }
    .bt-recent .bt-hide-sm { display: none; }
    .bt-recent td:first-child small { display: block; }
    .bt-recent td:last-child { white-space: normal; }
    .bt-recent td:last-child small { display: block; }
    .bt-risk dd { font-size: var(--fs-md); }
    /* 三栏 (上个月 / 本月至今 / 合计) 要在 375px 宽的手机上排得下：字小一点、小字可以换行 */
    .bt-win th, .bt-win td { white-space: normal; padding-left: 0.2rem; padding-right: 0.2rem; }
    .bt-win thead th b { font-size: var(--fs-xs); }
    .bt-win tbody td { font-size: var(--fs-xs); }
    .bt-win tbody th { font-size: var(--fs-xs); width: 26%; }
    .bt-win td small, .bt-win th small { font-size: var(--fs-xs); line-height: 1.3; }
    /* iPhone 输入框字号小于 16px 一点就会自动放大整页 */
    .dlg .cbt-src, .dlg .cbt-num { font-size: 16px; }
    .cbt-num { width: 4.6rem; }
    .cbt-num.cbt-wide { width: 6.8rem; }
    .cbt-x .cbt-p { padding-left: 1.65rem; }
    .cbt-cost .cbt-p { padding-left: 0; }
  }
"""

TOOLS_CSS = """
  /* ---- 周期: [分时 ▾] 天 周 月 ---- */
  .tf-compact { display: flex; align-items: center; gap: 0.15rem; flex: 1; min-width: 0; }
  .tf-intra { flex: 0 0 auto; }
  .tf-intra-btn .tf-caret { font-size: var(--fs-xs); color: var(--muted); margin-left: 0.05rem; }
  .tf-intra-btn[aria-selected="true"] { background: var(--page); border-color: var(--border); color: var(--text-primary); font-weight: 600; }
  .tf-menu { width: 180px; }
  .tf-menu .tb-menu-item { padding: 0.5rem 0.7rem; }
  @media (max-width: 640px) {
    /* 手机: 其他下拉 (图表类型…) 照旧从底部弹出，但要盖过底部的搜索栏；
       「分时」改成就在按钮下面弹出的 3 × 3 小格子 (以前从底部弹出、宽度又被 180px 卡住，被搜索栏挡住一半，4 小时点不到) */
    .tb-menu { z-index: 60; bottom: calc(0.5rem + env(safe-area-inset-bottom)); }
    .tf-menu {
      position: absolute; top: calc(100% + 6px); bottom: auto; left: 0; right: auto; z-index: 45;
      width: min(300px, calc(100vw - 2rem)); max-height: none; overflow: visible;
      display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.25rem; padding: 0.35rem;
    }
    .tf-menu[hidden] { display: none; }
    .tf-menu .tb-menu-item { justify-content: center; padding: 0.6rem 0.3rem; }
    .tf-menu .tb-menu-item small { display: none; }
  }
  .sv-toolbar .tf-compact { flex: 1; }

  /* ---- 信号卡片: 上榜理由的数字、SAR 价位 ---- */
  .card-tags span[title] { cursor: help; }
  .q-sub { font-weight: 500; color: var(--text-secondary); font-size: var(--fs-xs); }
  .quote-grid div[title] dt { text-decoration: underline dotted; text-underline-offset: 2px; cursor: help; }
  @media (min-width: 641px) { .quote-grid { grid-template-columns: repeat(auto-fill, minmax(6.8rem, 1fr)); } }

  /* ---- 完整图表对话框: 自选 / 计算器 / 分享 + 上一支下一支，下面一排关键数字 ---- */
  .sv-bar { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.4rem; margin: 0 0 0.5rem; }
  .sv-acts, .sv-nav { display: flex; align-items: center; gap: 0.35rem; }
  .dlg .sv-act {
    font: inherit; font-size: var(--fs-sm); padding: 0.32rem 0.7rem; border-radius: 999px; cursor: pointer; line-height: 1.2;
    color: var(--text-primary); background: var(--surface); border: 1px solid var(--border);
  }
  .dlg .sv-act:hover:not(:disabled) { border-color: color-mix(in srgb, var(--text-primary) 30%, transparent); }
  .dlg .sv-act:disabled { opacity: 0.35; cursor: default; }
  .dlg .sv-star[aria-pressed="true"] { color: #b88a00; border-color: color-mix(in srgb, #d9a400 55%, transparent); background: color-mix(in srgb, #d9a400 10%, var(--surface)); }
  .sv-nav span { font-size: var(--fs-xs); color: var(--muted); font-variant-numeric: tabular-nums; min-width: 3.5rem; text-align: center; }
  .dlg .sv-nav .sv-act { width: 2.1rem; padding: 0.3rem 0; text-align: center; font-size: var(--fs-lg); }
  .sv-stats {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(8.5rem, 1fr)); gap: 0.35rem 0.8rem; margin: 0 0 0.7rem;
    padding: 0.55rem 0.7rem; border-radius: 10px; background: var(--page); border: 1px solid var(--border);
  }
  .sv-stats div { min-width: 0; }
  .sv-stats dt { font-size: var(--fs-xs); color: var(--muted); }
  .sv-stats dd { margin: 0.05rem 0 0; font-size: var(--fs-md); font-weight: 600; font-variant-numeric: tabular-nums; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .sv-stats .soon dd { color: #b26b00; }
  .sv-range { display: block; position: relative; height: 4px; margin: 0.3rem 0 0.1rem; border-radius: 999px;
    background: linear-gradient(90deg, color-mix(in srgb, var(--down) 55%, transparent), color-mix(in srgb, var(--up) 55%, transparent)); }
  .sv-range i { position: absolute; top: 50%; width: 9px; height: 9px; margin: -4.5px 0 0 -4.5px; border-radius: 50%; background: var(--text-primary); border: 2px solid var(--surface); }
  .ann-sec { margin-top: 1rem; }
  .ann-list { list-style: none; margin: 0; padding: 0; }
  .ann-list li { display: grid; grid-template-columns: 5.6rem auto minmax(0, 1fr); align-items: baseline; gap: 0.2rem 0.6rem; padding: 0.5rem 0; border-bottom: 1px solid var(--border); font-size: var(--fs-md); }
  @media (max-width: 640px) {
    .ann-list li { grid-template-columns: auto minmax(0, 1fr); }
    .ann-list li a { grid-column: 1 / -1; }
    .ann-list li .ann-cat { justify-self: start; }
    .sv-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .fin-table tbody th, .fin-table thead th:first-child { position: sticky; left: 0; background: var(--surface); z-index: 1; }
  }
  .fc-chg { display: inline-flex; flex-wrap: wrap; gap: 0 0.5rem; justify-content: flex-end; }
  .fc-chg span { font-size: var(--fs-xs); }

  /* ---- 选股条件面板: 命中时的数值、回测 ---- */
  .sp-head-empty .sp-match { flex: 1 1 12rem; }
  .sp-vals { display: block; margin-top: 0.1rem; font-size: var(--fs-xs); color: var(--text-secondary); font-weight: 400; }
  .sp-bt-btn { margin: 0.1rem 0 0.6rem; }
  .sp-bt { margin: 0.2rem 0 0.7rem; padding: 0.55rem 0.7rem; border-radius: 10px; background: var(--page); border: 1px solid var(--border); }
  .sp-bt-head { display: flex; flex-wrap: wrap; align-items: center; gap: 0.3rem 0.5rem; margin: 0 0 0.4rem; font-size: var(--fs-xs); color: var(--text-secondary); }
  .sp-bt-head b { color: var(--text-primary); }
  .sp-bt .hint { margin: 0.45rem 0 0; }

  /* ---- ☰ 导航: 工具、自选 ---- */
  .dash-tools { display: grid; gap: 0.35rem; }
  .dash-tool {
    font: inherit; display: flex; flex-direction: column; align-items: flex-start; gap: 0.1rem; text-align: left; cursor: pointer;
    padding: 0.55rem 0.7rem; border-radius: 8px; border: 1px solid var(--border); background: var(--surface); color: var(--text-primary);
  }
  .dash-tool:hover { background: var(--page); }
  .dash-tool b { font-size: var(--fs-md); }
  .dash-tool small { font-size: var(--fs-xs); color: var(--muted); }
  .dash-witem { display: flex; align-items: stretch; gap: 0.25rem; }
  .dash-wopen {
    font: inherit; flex: 1; min-width: 0; display: grid; grid-template-columns: minmax(0, 1fr) auto auto; grid-template-rows: auto auto; column-gap: 0.6rem;
    align-items: baseline; text-align: left; padding: 0.45rem 0.65rem; border-radius: 8px; border: 1px solid var(--border); background: var(--surface); color: var(--text-primary); cursor: pointer;
  }
  .dash-wopen b { font-size: var(--fs-md); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .dash-wopen small { grid-row: 2; font-size: var(--fs-xs); color: var(--muted); }
  .dash-wpx { grid-row: 1 / span 2; align-self: center; font-size: var(--fs-sm); font-variant-numeric: tabular-nums; font-weight: 600; }
  .dash-wopen > span:last-child { grid-row: 1 / span 2; align-self: center; font-size: var(--fs-xs); font-variant-numeric: tabular-nums; }
  .dash-witem.off .dash-wopen { cursor: default; opacity: 0.6; }
  .dash-wpx.muted { font-weight: 400; color: var(--muted); font-size: var(--fs-xs); }
  .dash-wx { font: inherit; width: 2rem; border-radius: 8px; border: 1px solid var(--border); background: var(--surface); color: var(--muted); cursor: pointer; }
  .dash-wx:hover { color: var(--down); }
  .dash-dl .downloads { margin: 0; }

  /* ---- 股票计算器 ---- */
  .dlg.dlg-calc { width: min(560px, 100%); }
  .calc-stock { margin: 0 0 0.6rem; font-size: var(--fs-md); color: var(--text-secondary); }
  .calc-stock b { color: var(--text-primary); }
  .calc-tabs { margin: 0 0 0.8rem; }
  .calc-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.6rem 0.7rem; }
  .dlg .cf { display: flex; flex-direction: column; gap: 0.25rem; margin: 0; font-size: var(--fs-xs); color: var(--text-secondary); min-width: 0; }
  .dlg .cf input[type="number"] { width: 100%; height: 2.4rem; border-radius: 9px; background: var(--surface); font-variant-numeric: tabular-nums; }
  .cf-row { display: flex; align-items: center; gap: 0.4rem; }
  .cf-row input { flex: 1; min-width: 0; }
  .cf-row em { font-style: normal; font-size: var(--fs-sm); color: var(--text-secondary); }
  .calc-unit { flex: 0 0 auto; }
  .dlg .calc-unit span { padding: 0.3rem 0.65rem; }
  .calc-out { margin: 0.8rem 0 0.2rem; border-radius: 10px; background: var(--page); border: 1px solid var(--border); padding: 0.25rem 0.8rem; }
  .co-row { display: grid; grid-template-columns: auto minmax(0, 1fr); align-items: baseline; column-gap: 0.8rem; padding: 0.45rem 0; border-bottom: 1px solid var(--border); font-size: var(--fs-md); }
  .co-row:last-of-type { border-bottom: none; }
  .co-row > span { color: var(--text-secondary); }
  .co-row > b { text-align: right; font-weight: 600; font-variant-numeric: tabular-nums; }
  .co-row > small { grid-column: 1 / -1; text-align: right; font-size: var(--fs-xs); color: var(--muted); }
  .co-row.co-strong > b { font-size: var(--fs-lg); }
  .co-row.co-up > b { color: var(--up); }
  .co-row.co-down > b { color: var(--down); }
  .calc-out .calc-use { margin: 0.5rem 0 0.4rem; }
  .calc-fees { margin-top: 0.8rem; border-top: 1px solid var(--border); padding-top: 0.6rem; }
  .calc-fees summary { cursor: pointer; font-size: var(--fs-sm); font-weight: 500; margin-bottom: 0.6rem; }
  .calc-fee-foot { display: flex; align-items: center; gap: 0.5rem; margin: 0.6rem 0 0; }

  /* ---- 名词解释 ---- */
  .dlg.dlg-gloss { width: min(620px, 100%); }
  .gloss { margin: 0; }
  .gloss > div { padding: 0.65rem 0; border-bottom: 1px solid var(--border); scroll-margin-top: 0.5rem; }
  .gloss > div.on { background: color-mix(in srgb, var(--ema) 8%, transparent); border-radius: 8px; padding: 0.65rem 0.6rem; }
  .gloss dt { font-weight: 600; font-size: var(--fs-md); }
  .gloss dd { margin: 0.25rem 0 0; font-size: var(--fs-md); line-height: 1.7; color: var(--text-secondary); }
"""

TEMPLATE_BAR_HTML = """
<div class="tpl-bar" id="tpl-bar">
  <span>模板</span>
  <input type="text" id="tpl-name" class="tpl-name" maxlength="30" spellcheck="false" aria-label="筛选器名称 (当前模板 = 选股条件 + 图表指标，改名自动保存)" title="点一下改名，自动保存">
  <span id="tpl-status" class="tpl-status" aria-live="polite">✓ 已自动保存</span>
</div>
"""

DOWNLOADS_CSS = """
  /* ---- 📥 下载报告 (近 7 天 CSV / Excel / PDF) ---- */
  .downloads {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 8px;
    margin-bottom: 1.5rem;
    max-width: 560px;
  }
  .downloads > summary {
    cursor: pointer;
    padding: 0.55rem 0.9rem;
    font-size: var(--fs-md);
    font-weight: 600;
    list-style: none;
  }
  .downloads > summary::-webkit-details-marker { display: none; }
  .downloads > summary::after { content: " ▸"; color: var(--muted); }
  .downloads[open] > summary::after { content: " ▾"; }
  .downloads-body { padding: 0 0.9rem 0.8rem; }
  /* 日期选择条: 左旧右新，放不下时左右滑动 */
  .dl-days {
    display: flex;
    gap: 0.4rem;
    overflow-x: auto;
    scroll-snap-type: x proximity;
    padding: 0.1rem 0 0.5rem;
    scrollbar-width: thin;
  }
  .dl-day {
    flex: 0 0 auto;
    scroll-snap-align: end;
    display: flex;
    flex-direction: column;
    align-items: center;
    min-width: 3.6rem;
    padding: 0.3rem 0.5rem;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--page);
    color: var(--text-secondary);
    font: inherit;
    cursor: pointer;
    line-height: 1.25;
  }
  .dl-day b { font-size: var(--fs-md); color: var(--text-primary); }
  .dl-day small { font-size: var(--fs-xs); }
  .dl-day .dl-sig { color: var(--up); font-size: var(--fs-xs); font-weight: 600; }
  .dl-day[aria-checked="true"] { border-color: var(--text-primary); background: var(--surface); box-shadow: inset 0 0 0 1px var(--text-primary); }
  .dl-day:focus-visible { outline: 2px solid var(--ema); outline-offset: 1px; }
  .dl-picked { border-top: 1px solid var(--border); padding-top: 0.55rem; }
  .dl-meta { font-size: var(--fs-sm); color: var(--text-secondary); margin: 0 0 0.45rem; }
  .dl-meta b { color: var(--text-primary); }
  .dl-combined { font-size: var(--fs-xs); margin: 0.7rem 0 0; color: var(--muted); }
  .dl-link {
    display: inline-block;
    padding: 0.2rem 0.75rem;
    margin: 0 0.3rem 0.2rem 0;
    border: 1px solid var(--border);
    border-radius: 999px;
    color: var(--text-primary);
    text-decoration: none;
    font-size: var(--fs-sm);
  }
  .dl-combined .dl-link { padding: 0.1rem 0.5rem; font-size: var(--fs-xs); }
  .dl-link:hover { background: var(--page); }
"""

DASH_CSS = """
  /* ---- 左上角 ☰ 导航 (抽屉): 市场 (马股 / 美股) · 概览 · 筛选器种类 ---- */
  .topbar { display: flex; align-items: center; gap: 0.6rem; margin: 0 0 0.25rem; }
  .topbar h1 { margin: 0; min-width: 0; }
  .dash-btn {
    flex: 0 0 auto; width: 2.4rem; height: 2.4rem; display: inline-flex; align-items: center; justify-content: center;
    font: inherit; font-size: var(--fs-xl); line-height: 1; color: var(--text-primary); cursor: pointer;
    background: var(--surface); border: 1px solid var(--border); border-radius: 8px;
  }
  .dash-btn:hover { background: var(--page); }
  .dash-btn[aria-expanded="true"] { background: var(--text-primary); color: var(--surface); }
  html.dash-open { overflow: hidden; }
  html.dash-open .dock { display: none; }
  .dash-backdrop { position: fixed; inset: 0; z-index: 46; background: rgba(0, 0, 0, 0.4); }
  .dash {
    position: fixed; top: 0; bottom: 0; left: 0; z-index: 47;
    width: min(340px, 88vw); overflow-y: auto; overscroll-behavior: contain;
    background: var(--surface); color: var(--text-primary); border-right: 1px solid var(--border);
    box-shadow: 12px 0 40px rgba(0, 0, 0, 0.25);
    padding: 0.8rem 1rem calc(1.2rem + env(safe-area-inset-bottom));
  }
  .dash-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.4rem; }
  .dash-head b { font-size: var(--fs-lg); }
  .dash-x { background: none; border: none; color: var(--text-secondary); font-size: var(--fs-xxl); line-height: 1; padding: 0.1rem 0.4rem; border-radius: 6px; cursor: pointer; }
  .dash-x:hover { background: var(--page); color: var(--text-primary); }
  .dash-sec { border-top: 1px solid var(--border); padding: 0.7rem 0 0.8rem; }
  .dash-sec h2 { margin: 0 0 0.5rem; font-size: var(--fs-xs); font-weight: 600; color: var(--muted); letter-spacing: 0.04em; }
  .dash-mkts { display: grid; grid-template-columns: 1fr 1fr; gap: 0.5rem; }
  .dash-mkt {
    display: flex; flex-direction: column; gap: 0.1rem; padding: 0.5rem 0.65rem; border-radius: 8px;
    border: 1px solid var(--border); background: var(--page); color: var(--text-primary); text-decoration: none;
  }
  .dash-mkt b { font-size: var(--fs-md); }
  .dash-mkt small { font-size: var(--fs-xs); color: var(--muted); line-height: 1.35; }
  .dash-mkt.on { border-color: var(--text-primary); box-shadow: inset 0 0 0 1px var(--text-primary); background: var(--surface); }
  a.dash-mkt:not(.on):hover { border-color: var(--text-secondary); }
  .dash-mkt.off { opacity: 0.6; }
  .dash-stats { display: grid; grid-template-columns: 1fr 1fr; gap: 0.55rem 0.8rem; margin: 0; }
  .dash-stats dt { font-size: var(--fs-xs); color: var(--muted); }
  .dash-stats dd { margin: 0; font-size: var(--fs-lg); font-weight: 600; font-variant-numeric: tabular-nums; }
  .dash-stats dd.dash-time { font-size: var(--fs-sm); font-weight: 500; }
  .dash-note { margin: 0.55rem 0 0; font-size: var(--fs-xs); color: var(--muted); line-height: 1.5; }
  .dash-links { list-style: none; margin: 0.6rem 0 0; padding: 0; display: flex; flex-wrap: wrap; gap: 0.35rem; }
  .dash-links a {
    display: inline-block; font-size: var(--fs-xs); color: var(--text-primary); text-decoration: none;
    border: 1px solid var(--border); border-radius: 999px; padding: 0.2rem 0.65rem;
  }
  .dash-links a:hover { background: var(--page); }
  .dash-sub { margin: 0.2rem 0 0.35rem; font-size: var(--fs-xs); font-weight: 500; color: var(--text-secondary); }
  .dash-list { display: flex; flex-direction: column; gap: 0.3rem; margin-bottom: 0.6rem; }
  .dash-item {
    display: flex; flex-direction: column; align-items: flex-start; gap: 0.1rem; width: 100%; text-align: left;
    font: inherit; color: var(--text-primary); background: none; cursor: pointer;
    border: 1px solid var(--border); border-radius: 8px; padding: 0.45rem 0.65rem;
  }
  .dash-item:hover { background: var(--page); }
  .dash-row { display: flex; gap: 0.3rem; align-items: stretch; }
  .dash-row .dash-item { flex: 1; min-width: 0; }
  .dash-mini { flex: none; width: 2.4rem; font: inherit; font-size: var(--fs-md); background: none; color: var(--text-secondary);
    border: 1px solid var(--border); border-radius: 8px; cursor: pointer; }
  .dash-mini:hover { background: var(--page); color: var(--text-primary); }
  .dash-item.on { border-color: var(--text-primary); box-shadow: inset 3px 0 0 var(--text-primary); }
  .dash-item-name { font-size: var(--fs-md); font-weight: 600; }
  .dash-item small { font-size: var(--fs-xs); color: var(--muted); line-height: 1.4; }
  .dash-actions { display: flex; gap: 0.4rem; flex-wrap: wrap; margin: 0 0 0.8rem; }
  .dash-act {
    font: inherit; font-size: var(--fs-xs); color: var(--text-primary); cursor: pointer;
    background: var(--page); border: 1px solid var(--border); border-radius: 999px; padding: 0.25rem 0.75rem;
  }
  .dash-act.primary { background: var(--text-primary); color: var(--surface); border-color: var(--text-primary); }
"""

STRATEGY_CSS = """
  /* ---- 筛选器: 自定义选股条件面板 (内容由 report.js 生成) + "后台信号"小标题 ---- */
  .strategy-panel { background: var(--surface); border: 1px solid var(--border); border-radius: 10px; padding: 0.75rem 0.9rem 0.8rem; }
  .strategy-panel:empty { display: none; }
  .sp-head { display: flex; flex-wrap: wrap; align-items: center; gap: 0.3rem 0.6rem; }
  .sp-title { font-weight: 600; font-size: var(--fs-md); }
  .sp-match { font-size: var(--fs-xs); color: var(--muted); }
  .sp-actions { margin-left: auto; display: flex; gap: 0.4rem; }
  .sp-btn {
    font: inherit; font-size: var(--fs-sm); color: var(--text-primary); cursor: pointer; white-space: nowrap;
    background: var(--page); border: 1px solid var(--border); border-radius: 999px; padding: 0.3rem 0.8rem;
  }
  .sp-btn:hover { border-color: var(--text-secondary); }
  .sp-btn.primary { background: var(--text-primary); color: var(--surface); border-color: var(--text-primary); }
  .sp-empty { margin: 0.5rem 0 0; font-size: var(--fs-sm); color: var(--text-secondary); line-height: 1.6; }
  .sp-rules { list-style: none; margin: 0.6rem 0 0; padding: 0; display: flex; flex-wrap: wrap; align-items: center; gap: 0.4rem 0.35rem; }
  .sp-join { font-size: var(--fs-xs); color: var(--muted); padding: 0 0.05rem; }
  .sp-rule {
    font-size: var(--fs-xs); line-height: 1.4; padding: 0.15rem 0.6rem; border-radius: 999px; max-width: 100%;
    border: 1px solid var(--border); background: var(--page); color: var(--text-secondary);
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }
  .sp-rule.err { color: var(--down); border-color: color-mix(in srgb, var(--down) 45%, transparent); }
  .sp-err { margin: 0.4rem 0 0; font-size: var(--fs-xs); color: var(--down); }
  .sp-stat { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0.1rem 0.35rem; margin: 0.8rem 0 0.4rem; font-size: var(--fs-sm); color: var(--text-secondary); }
  .sp-stat b { color: var(--text-primary); font-size: var(--fs-xxl); line-height: 1; font-variant-numeric: tabular-nums; }
  .sp-stat small { margin-left: auto; font-size: var(--fs-xs); color: var(--muted); }
  .sp-hits { list-style: none; margin: 0; padding: 0; border-top: 1px solid var(--border); }
  .sp-hit {
    display: grid; grid-template-columns: 1.8rem minmax(0, 1fr) auto 4.6rem 4.4rem; align-items: baseline; gap: 0.5rem;
    padding: 0.5rem 0.3rem; border-bottom: 1px solid var(--border); cursor: pointer; font-size: var(--fs-md);
  }
  .sp-hit:hover { background: var(--page); }
  .sp-hit:focus-visible { outline: 2px solid var(--ema); outline-offset: -2px; }
  .sp-idx { color: var(--muted); font-size: var(--fs-xs); text-align: right; font-variant-numeric: tabular-nums; }
  .sp-name { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .sp-code { color: var(--muted); font-size: var(--fs-xs); margin-left: 0.3rem; }
  .sp-sig { font-size: var(--fs-xs); color: var(--ema); border: 1px solid currentColor; border-radius: 4px; padding: 0 0.25rem; margin-left: 0.3rem; }
  .sp-price, .sp-chg, .sp-vol { text-align: right; font-variant-numeric: tabular-nums; }
  .sp-price { font-weight: 600; }
  .sp-vol { color: var(--text-secondary); font-size: var(--fs-xs); }
  .sp-more { display: block; margin: 0.6rem auto 0; }
  .sp-loading { margin: 0.6rem 0 0.2rem; font-size: var(--fs-sm); color: var(--muted); }
  h3.subsection { font-size: var(--fs-lg); margin: 1.5rem 0 0.15rem; }
  .sub-note { margin: 0 0 0.8rem; font-size: var(--fs-xs); color: var(--muted); line-height: 1.5; }

  /* ---- 条件编辑器对话框 (report.js openRulesDialog)：每条条件一张小卡片，用 grid 对齐 ----
     手机三行:  ① 条件 ········ 🗑   /   [左边 ▾        ][长度]   /   [比较][右边 ▾ ][长度或数字]
     长度、数字固定在最右一栏，所有下拉框右边对齐；没有长度的地方，下拉框直接占满那一栏 (has-alen / has-blen 控制) */
  .dlg.dlg-rules { width: min(760px, 100%); }
  .rules-dlg { display: flex; flex-direction: column; gap: 0.8rem; }
  .rl-top { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.5rem 1rem; }
  .dlg .rl-min { display: inline-flex; flex-direction: row; align-items: center; gap: 0.4rem; margin: 0; font-size: var(--fs-md); color: var(--text-secondary); }
  .rl-min[hidden] { display: none; }
  .dlg .rl-min .rl-minin { width: 4.4rem; height: 2.5rem; margin: 0; font: inherit; font-size: 16px; text-align: right; padding: 0 0.6rem;
    color: var(--text-primary); background: var(--surface); border: 1px solid var(--border); border-radius: 9px; }
  /* 分段选择 (全部满足 / 任一满足、成立 / 不成立)：真正的 radio 藏起来，外观是一条胶囊 */
  .rl-seg {
    display: inline-flex; gap: 2px; padding: 3px; border-radius: 10px;
    background: color-mix(in srgb, var(--text-primary) 6%, var(--surface)); border: 1px solid var(--border);
  }
  .dlg .rl-seg label { display: block; position: relative; margin: 0; font-size: var(--fs-md); color: var(--text-secondary); }
  .rl-seg input { position: absolute; opacity: 0; width: 1px; height: 1px; margin: 0; pointer-events: none; }
  .rl-seg span { display: block; padding: 0.38rem 0.8rem; border-radius: 7px; cursor: pointer; white-space: nowrap; transition: background 0.15s, color 0.15s; }
  .rl-seg label:hover span { color: var(--text-primary); }
  .rl-seg input:checked + span {
    background: var(--surface); color: var(--text-primary); font-weight: 600;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.14), 0 0 0 1px var(--border);
  }
  .rl-seg input:focus-visible + span { outline: 2px solid var(--ema); outline-offset: 1px; }
  .rl-live { margin: 0; font-size: var(--fs-sm); color: var(--text-secondary); white-space: nowrap; font-variant-numeric: tabular-nums; }
  .rl-live b { color: var(--text-primary); font-size: var(--fs-lg); margin: 0 0.1rem; }
  .rl-live span { color: var(--muted); }
  .rl-list { display: flex; flex-direction: column; gap: 0.6rem; }
  /* 一条条件一行：编号 · 左边 · 天数 · 比较 · 右边 · 天数 · 删除 (手机也一样，框缩窄)；指标参数 / 提示才另起一行小字 */
  .rl-row {
    display: grid; align-items: center; gap: 0.3rem;
    grid-template-columns: 1.1rem minmax(0, 1fr) 2.8rem auto minmax(0, 1fr) 3.2rem 1.5rem;
    grid-template-areas: "no a a op b b del";
    padding: 0.4rem 0.45rem; border-radius: 10px;
    background: color-mix(in srgb, var(--text-primary) 4%, var(--surface)); border: 1px solid var(--border);
  }
  .rl-row.has-alen { grid-template-areas: "no a alen op b b del"; }
  .rl-row.has-blen { grid-template-areas: "no a a op b blen del"; }
  .rl-row.has-alen.has-blen { grid-template-areas: "no a alen op b blen del"; }
  .rl-row.is-bool { grid-template-areas: "no a a op op op del"; }
  .rl-row.is-bool.has-alen { grid-template-areas: "no a alen op op op del"; }
  .rl-row.is-formula { grid-template-areas: "no f f f f f del"; }
  .rl-no-t { display: none; }
  .rl-warn, .rl-err, .rl-params { grid-column: 2 / -1; }
  .rl-no { grid-area: no; display: flex; align-items: center; gap: 0.45rem; font-size: var(--fs-xs); color: var(--muted); }
  .rl-no b {
    display: inline-grid; place-items: center; width: 1.4rem; height: 1.4rem; border-radius: 50%;
    font-size: var(--fs-xs); font-weight: 600; color: var(--text-primary); background: var(--surface); border: 1px solid var(--border);
    font-variant-numeric: tabular-nums;
  }
  .rl-a { grid-area: a; }
  .rl-alen { grid-area: alen; }
  .rl-op { grid-area: op; }
  .rl-b { grid-area: b; }
  .rl-blen { grid-area: blen; }
  .rl-formula { grid-area: f; }
  .rl-row .rl-seg { justify-self: start; }
  /* 下拉框 / 输入框统一 40px 高、同一个圆角和边框；下拉箭头自己画 (iPhone、安卓、电脑看起来都一样) */
  .dlg .rl-row .rl-ctl {
    display: block; width: 100%; min-width: 0; height: 2.5rem; margin: 0;
    font: inherit; font-size: var(--fs-md); color: var(--text-primary);
    background-color: var(--surface); border: 1px solid var(--border); border-radius: 9px; padding: 0 0.75rem;
    transition: border-color 0.15s, box-shadow 0.15s;
  }
  .dlg .rl-row select.rl-ctl {
    -webkit-appearance: none; appearance: none; cursor: pointer; padding-right: 2rem;
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 12 8'%3E%3Cpath d='M1 1.5l5 5 5-5' fill='none' stroke='%23898781' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E");
    background-repeat: no-repeat; background-position: right 0.75rem center; background-size: 0.68rem;
  }
  .dlg .rl-row select.rl-op { text-align: center; text-align-last: center; padding: 0 1.6rem 0 0.6rem; background-position: right 0.55rem center; }
  @media (max-width: 640px) {
    .dlg .rl-row .rl-ctl { height: 2.2rem; padding: 0 0.3rem; border-radius: 8px; }
    .dlg .rl-row select.rl-ctl { padding: 0 0.3rem; background-image: none; text-align: center; text-align-last: center; } /* 手机上不画下拉箭头，字才放得下 */
    .dlg .rl-row select.rl-op { padding: 0 0.25rem; min-width: 2.4rem; }
    .rl-row { padding: 0.35rem 0.35rem; }
    .dlg .rl-row .rl-suf { display: none; }
    .dlg .rl-row .rl-pnum input.rl-ctl { width: 3.6rem; height: 1.9rem; }
    .rl-params { font-size: var(--fs-xs); gap: 0.2rem 0.5rem; }
    .rl-params-t { display: none; }
    .rl-del { width: 1.7rem; height: 1.7rem; }
    .rl-no b { width: 1.2rem; height: 1.2rem; font-size: var(--fs-xs); }
  }
  .dlg .rl-row .rl-ctl:hover { border-color: color-mix(in srgb, var(--text-primary) 28%, transparent); }
  .dlg .rl-row .rl-ctl:focus { outline: none; border-color: var(--ema); box-shadow: 0 0 0 3px color-mix(in srgb, var(--ema) 25%, transparent); }
  .dlg .rl-row textarea.rl-ctl {
    height: auto; min-height: 2.5rem; padding: 0.55rem 0.75rem; line-height: 1.5; resize: vertical;
    font-family: var(--font); font-size: var(--fs-md);
  }
  .dlg .rl-num { position: relative; display: block; margin: 0; }
  .dlg .rl-row .rl-num input { text-align: right; padding-right: 2.1rem; font-variant-numeric: tabular-nums; -moz-appearance: textfield; }
  .dlg .rl-row .rl-num.no-suf input { padding-right: 0.75rem; }
  .rl-num input::-webkit-outer-spin-button, .rl-num input::-webkit-inner-spin-button { -webkit-appearance: none; margin: 0; }
  @media (max-width: 640px) { /* 手机：天数 / 数字框不留单位的位置 (不然数字被挤出框外看不到)；成交量的 M 保留 */
    .dlg .rl-row .rl-num input.rl-ctl { padding: 0 0.3rem; text-align: center; }
    .dlg .rl-row .rl-num.suf-m input.rl-ctl { padding-right: 1.1rem; }
    .dlg .rl-row .rl-num.suf-m .rl-suf { display: block; right: 0.35rem; }
  }
  .rl-suf { position: absolute; right: 0.7rem; top: 50%; transform: translateY(-50%); font-size: var(--fs-xs); color: var(--muted); pointer-events: none; }
  .rl-btn { font: inherit; cursor: pointer; }
  .rl-del {
    grid-area: del; justify-self: end; width: 2rem; height: 2rem; display: inline-grid; place-items: center;
    border-radius: 8px; border: 1px solid transparent; background: transparent; color: var(--muted); padding: 0;
  }
  .rl-del:hover, .rl-del:focus-visible { color: var(--down); background: color-mix(in srgb, var(--down) 12%, transparent); outline: none; }
  .rl-del .ico { width: 15px; height: 15px; }
  /* 指标参数 (Supertrend 的 ATR / 倍数、SAR、MACD)：条件卡片里多一行小框 */
  .rl-params { grid-column: 1 / -1; display: flex; flex-wrap: wrap; align-items: center; gap: 0.35rem 0.7rem; font-size: var(--fs-xs); color: var(--text-secondary); }
  .rl-params-t { color: var(--muted); }
  .dlg .rl-pnum { display: inline-flex; flex-direction: row; align-items: center; gap: 0.35rem; margin: 0; } /* 参数名放在框左边，同一行 */
  .dlg .rl-row .rl-pnum input.rl-ctl { width: 4.8rem; text-align: right; padding: 0 0.6rem; font-variant-numeric: tabular-nums; -moz-appearance: textfield; } /* 跟其他框一样 40px 高 */
  .rl-pnum input::-webkit-outer-spin-button, .rl-pnum input::-webkit-inner-spin-button { -webkit-appearance: none; margin: 0; }
  .rl-warn, .rl-err { grid-column: 1 / -1; margin: 0; font-size: var(--fs-xs); line-height: 1.5; }
  .rl-warn { color: var(--text-secondary); }
  .rl-warn::before { content: "⚠ "; color: #d08a00; }
  .rl-err { color: var(--down); }
  .rl-add { display: grid; grid-template-columns: 1fr 1fr; gap: 0.5rem; }
  .rl-add .rl-btn {
    display: inline-flex; align-items: center; justify-content: center; gap: 0.4rem; height: 2.75rem;
    font-size: var(--fs-md); color: var(--text-primary); background: transparent;
    border: 1px dashed color-mix(in srgb, var(--text-primary) 30%, transparent); border-radius: 10px;
  }
  .rl-add .rl-btn:hover { border-style: solid; background: color-mix(in srgb, var(--text-primary) 5%, transparent); }
  .rl-add .rl-btn b { font-weight: 500; color: var(--ema); }
  .rl-help { border-top: 1px solid var(--border); padding-top: 0.65rem; font-size: var(--fs-sm); color: var(--text-secondary); }
  .rl-help summary { cursor: pointer; list-style: none; display: inline-flex; align-items: center; gap: 0.4rem; font-weight: 500; }
  .rl-help summary::-webkit-details-marker { display: none; }
  .rl-help summary::before { content: "›"; display: inline-block; width: 0.8em; text-align: center; font-size: 1.15em; transition: transform 0.15s; }
  .rl-help[open] summary::before { transform: rotate(90deg); }
  .rl-help ul { margin: 0.5rem 0 0; padding-left: 1.15rem; line-height: 1.75; }
  .rl-help li + li { margin-top: 0.2rem; }
  .rl-help code {
    font-family: var(--font); font-size: inherit;
    background: color-mix(in srgb, var(--text-primary) 7%, transparent); padding: 0.05rem 0.3rem; border-radius: 4px;
  }
  .rl-empty { font-size: var(--fs-md); color: var(--muted); margin: 0; padding: 1rem; text-align: center; border: 1px dashed var(--border); border-radius: 12px; }
  /* 电脑: 框宽一点 */
  @media (min-width: 641px) {
    .rl-row { grid-template-columns: 1.5rem minmax(0, 1fr) 5.6rem 4.8rem minmax(0, 1fr) 6.4rem 2.1rem; gap: 0.5rem; padding: 0.55rem 0.6rem; }
  }
  /* 没有鼠标的设备 (手机 / 平板)：字号 16px，iPhone 点进去才不会自动放大整页 */
  @media (hover: none) {
    .dlg .rl-row .rl-ctl, .dlg .rl-row textarea.rl-ctl { font-size: 16px; }
  }
  .rl-foot-note { margin: 0; font-size: var(--fs-xs); color: var(--muted); }
  .tpl-backup { margin-top: 0.9rem; }
  @media (max-width: 640px) {
    .sp-hit { grid-template-columns: 1.4rem minmax(0, 1fr) auto 4.2rem; gap: 0.4rem; }
    .sp-vol { display: none; }
  }
"""

# 界面风格 (标准报告 / 终端版) 记在 localStorage["bursa_ui"]：选了终端，打开报告就直接跳到 terminal/ (只有马股有终端版)。
# 网址加 ?ui=std 一定显示标准版
UI_REDIRECT_JS = ("<script>try{var u=new URLSearchParams(location.search).get('ui');"
                  "if(u==='std'||u==='term')localStorage.setItem('bursa_ui',u);"
                  "if(localStorage.getItem('bursa_ui')==='term')location.replace('terminal/')}catch(e){}</script>\n")

