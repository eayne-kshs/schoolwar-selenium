# -*- coding: utf-8 -*-
import time
import random
from selenium import webdriver

GAME_URL = "https://schoolwar.yunhaigames.com"

BUILD_GRAPH_JS = """
window.__dfsNodes = (() => {
  const nodes = [];
  document.querySelectorAll('#map g.node').forEach((g) => {
    const c = g.querySelector('circle.dot');
    if (!c) return;
    nodes.push({
      el: g,
      dot: c,
      x: +c.getAttribute('cx'),
      y: +c.getAttribute('cy'),
      neighbors: []
    });
  });
  const findNode = (x, y) => nodes.find(n => Math.hypot(n.x-x, n.y-y) < 0.5);
  document.querySelectorAll('#map line.road').forEach(line => {
    const n1 = findNode(+line.getAttribute('x1'), +line.getAttribute('y1'));
    const n2 = findNode(+line.getAttribute('x2'), +line.getAttribute('y2'));
    if (n1 && n2 && n1 !== n2) {
      if (!n1.neighbors.includes(n2)) n1.neighbors.push(n2);
      if (!n2.neighbors.includes(n1)) n2.neighbors.push(n1);
    }
  });
  return nodes;
})();
return window.__dfsNodes ? window.__dfsNodes.length : 0;
"""

FIND_NEXT_JS = """
const nodes = window.__dfsNodes;
const currentEl = document.querySelector('#map g.node.sel');
const skipped = new Set(arguments[0]);
const shouldSkipCurrent = arguments[1];
const fallbackList = arguments[2] || [];
const fallbackCursor = arguments[3] || 0;

const idx = new Map(nodes.map((n, i) => [n.el, i]));
const currentIdx = currentEl ? idx.get(currentEl) : -1;

if (shouldSkipCurrent && currentIdx !== -1) {
  skipped.add(currentIdx);
}

const getCenter = (n) => {
  const target = n.dot || n.el;
  const r = target.getBoundingClientRect();
  return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
};

const isInViewport = (pos) => {
  return pos.x > 20 && pos.x < (window.innerWidth - 20) &&
         pos.y > 60 && pos.y < (window.innerHeight - 80);
};

const getFallbackNode = () => {
  const validFb = fallbackList.filter(i => i >= 0 && i < nodes.length);
  if (validFb.length > 0) {
    const targetFbIdx = validFb[fallbackCursor % validFb.length];
    const fb = nodes[targetFbIdx];
    const pos = getCenter(fb);
    return {
      ...pos,
      idx: targetFbIdx,
      currentIdx,
      isFallback: true,
      nextCursor: (fallbackCursor + 1) % validFb.length,
      inView: isInViewport(pos)
    };
  }
  return null;
};

const valid = nodes.filter(n => n.el.classList.contains('can') && !skipped.has(idx.get(n.el)));

if (valid.length === 0) {
  if (currentEl && currentEl.classList.contains('can')) {
    const n = nodes.find(n => n.el === currentEl);
    if (n) {
      const pos = getCenter(n);
      return { ...pos, idx: idx.get(n.el), currentIdx, clearSkipped: true, inView: isInViewport(pos) };
    }
  }
  const anyCan = nodes.find(n => n.el.classList.contains('can'));
  if (anyCan) {
    const pos = getCenter(anyCan);
    return { ...pos, idx: idx.get(anyCan.el), currentIdx, clearSkipped: true, inView: isInViewport(pos) };
  }
  return getFallbackNode();
}

let start = nodes.find(n => n.el === currentEl) || nodes.find(n => n.el.classList.contains('mine'));
if (!start) start = valid[0];

const visited = new Set();
const stack = [start];
let fallbackTarget = null;

while (stack.length) {
  const cur = stack.pop();
  if (visited.has(cur)) continue;
  visited.add(cur);
  if (cur.el !== currentEl && cur.el.classList.contains('can') && !skipped.has(idx.get(cur.el))) {
    const pos = getCenter(cur);
    const inView = isInViewport(pos);
    if (inView) {
      return { ...pos, idx: idx.get(cur.el), currentIdx, inView: true };
    }
    if (!fallbackTarget) {
      fallbackTarget = { ...pos, idx: idx.get(cur.el), currentIdx, inView: false };
    }
  }
  for (const nx of cur.neighbors) if (!visited.has(nx)) stack.push(nx);
}

if (fallbackTarget) return fallbackTarget;

const pos = getCenter(valid[0]);
return { ...pos, idx: idx.get(valid[0].el), currentIdx, inView: isInViewport(pos) };
"""

STATE_JS = """
const sel = document.querySelector('#map g.node.sel');
const btn = document.getElementById('actBtn');
const nodes = window.__dfsNodes || [];
const selIdx = sel ? nodes.findIndex(n => n.el === sel) : -1;
return {
  hasSel: !!sel,
  selIdx: selIdx,
  btnExists: !!btn,
  btnOff: btn ? btn.classList.contains('off') : true,
  btnHeal: btn ? btn.classList.contains('heal') : false
};
"""

CLICK_ANY_ACT_BTN_JS = """
const btn = document.getElementById('actBtn');
if (!btn || btn.classList.contains('off')) return null;
const r = btn.getBoundingClientRect();
return { x: r.left + r.width/2, y: r.top + r.height/2 };
"""

def click_at(driver, x, y):
    x, y = int(round(x)), int(round(y))
    driver.execute_cdp_cmd("Input.dispatchMouseEvent",
        {"type": "mouseMoved", "x": x, "y": y})
    driver.execute_cdp_cmd("Input.dispatchMouseEvent",
        {"type": "mousePressed", "x": x, "y": y, "button": "left", "clickCount": 1})
    time.sleep(0.015)
    driver.execute_cdp_cmd("Input.dispatchMouseEvent",
        {"type": "mouseReleased", "x": x, "y": y, "button": "left", "clickCount": 1})

def parse_node_input(node_count):
    while True:
        raw = input(
            f"無其他節點時返回的節點編號（預設 46，可輸入 0~{node_count - 1} 或逗號分隔如 46,128，輸入 -1 則直接結束）："
        ).strip()
        if raw == "":
            return [46] if node_count > 46 else []
        if raw == "-1":
            return []
        parts = [p.strip() for p in raw.split(",") if p.strip()]
        if parts and all(p.isdigit() for p in parts):
            nums = [int(p) for p in parts if 0 <= int(p) < node_count]
            if len(nums) == len(parts):
                return nums
        print(f"輸入格式錯誤或超出範圍（有效編號：0 ~ {node_count - 1}），請重新輸入。")

def main():
    print("[1/4] 正在啟動獨立的臨時 Chrome 瀏覽器...", flush=True)
    options = webdriver.ChromeOptions()
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--start-maximized")

    try:
        driver = webdriver.Chrome(options=options)
        driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
            "source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        })
    except Exception as e:
        print("啟動瀏覽器失敗：", e, flush=True)
        return

    print(f"[2/4] 正在開啟網頁：{GAME_URL}", flush=True)
    driver.get(GAME_URL)

    print("\n==========================================")
    print("請在剛開啟的瀏覽器中完成登入並進入地圖畫面")
    print("==========================================")
    input("準備好後，請回到這裡按 Enter 開始設定：")

    node_count = driver.execute_script(BUILD_GRAPH_JS)
    print(f"[3/4] 讀取成功！地圖節點總數：{node_count}（編號 0 ~ {node_count - 1}）")
    if not node_count:
        print("找不到節點，請確認已在正確的地圖畫面。")
        input("按 Enter 關閉瀏覽器...")
        driver.quit()
        return

    total = int(input("次數（預設 150）：") or "150")
    timeout_s = float(input("攻擊單一節點逾時秒數（預設 180）：") or "180")
    wait_switch_s = float(input("打完/未就緒時，先按幾秒再切換（預設 10）：") or "10")
    fallback_list = parse_node_input(node_count)
    interval_ms = int(input("點擊間隔毫秒（預設 140）：") or "140")
    jitter_ms = int(input("隨機抖動毫秒（預設 40）：") or "40")

    skipped = []
    clicked = 0
    last_sel_idx = -1
    node_start = time.time()
    idle_start = None
    last_target_pos = None
    fb_cursor = 0

    fb_msg = f"無目標時返回節點 {['#' + str(i) for i in fallback_list]}" if fallback_list else "無目標時直接結束"
    print(f"\n[4/4] 開始執行 DFS，目標 {total} 次點擊（{fb_msg}）")

    try:
        while clicked < total:
            st = driver.execute_script(STATE_JS)
            now = time.time()

            if st["selIdx"] != last_sel_idx:
                last_sel_idx = st["selIdx"]
                node_start = now
                idle_start = None

            is_not_attacking = (not st["hasSel"] or not st["btnExists"] or st["btnOff"] or st["btnHeal"])
            is_attack_timeout = st["hasSel"] and (now - node_start) > timeout_s

            need_next = False

            if is_attack_timeout:
                need_next = True
            elif is_not_attacking:
                if idle_start is None:
                    idle_start = now
                    print(f"目前非攻擊狀態，先持續按 {wait_switch_s} 秒再切換...", flush=True)
                if (now - idle_start) >= wait_switch_s:
                    need_next = True
            else:
                idle_start = None

            if need_next:
                target = driver.execute_script(FIND_NEXT_JS, skipped, is_attack_timeout, fallback_list, fb_cursor)
                if target is None:
                    print("DFS 搜尋完畢：無可攻擊節點")
                    break

                target_idx = target["idx"]

                if target.get("clearSkipped"):
                    skipped.clear()
                elif target.get("currentIdx", -1) != -1 and target["currentIdx"] not in skipped:
                    if target["currentIdx"] not in fallback_list:
                        skipped.append(target["currentIdx"])

                if target.get("isFallback"):
                    fb_cursor = target.get("nextCursor", 0)
                    print(f"無其他可攻擊節點，返回指定節點 #{target_idx}", flush=True)
                else:
                    print(f"切換目標至節點 #{target_idx}", flush=True)

                last_target_pos = (target["x"], target["y"])
                click_at(driver, target["x"], target["y"])

                node_start = now
                idle_start = now
                time.sleep(0.25)
                continue

            pos = driver.execute_script(CLICK_ANY_ACT_BTN_JS)
            if pos:
                click_at(driver, pos["x"], pos["y"])
                clicked += 1
                if clicked % 10 == 0:
                    print(f"已點擊 {clicked}/{total} 次", flush=True)
            elif last_target_pos:
                click_at(driver, last_target_pos[0], last_target_pos[1])

            time.sleep(interval_ms / 1000 + random.random() * jitter_ms / 1000)

        print(f"完成：共 {clicked} 次點擊。")
    finally:
        input("按 Enter 關閉臨時瀏覽器並結束程式...")
        driver.quit()
if __name__ == "__main__":
    main()
