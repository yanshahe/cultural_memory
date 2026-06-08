import requests
import json
import time
import csv
import re
from pathlib import Path

# ====================================================================
#  配置区 (和之前一样的 Cookie)
# ====================================================================
BOOK_ID = 1979049

CSRF_TOKEN = "53d02627-1b0e-421b-a423-934a03eded68"
SIGN_VALUE = "ab61df1f490f4fd59d292127ee9b5994"
SIGN_TIME = "1775876788"

COOKIE_STRING = (
    "supportwebp=true; newstatisticUUID=1774423554_680931417; "
    "fu=813278976; "
    "_csrfToken=53d02627-1b0e-421b-a423-934a03eded68; "
    "supportWebp=true; "
    "abPolicies=%7B%22g17%22%3A0%2C%22g16%22%3A1%2C%22g18%22%3A1%2C%22g19%22%3A0%2C%22g14%22%3A1%7D; "
    "traffic_search_engine=; "
    "qdrs=0%7C3%7C0%7C0%7C1; "
    "showSectionCommentGuide=1; "
    "qdgd=1; "
    "rcr=1979049; "
    "Hm_lvt_f00f67093ce2f38f215010b699629083=1775625724,1775825178,1775875220; "
    "HMACCOUNT=EA67E54BF9F91B37; "
    "ywkey=yw2ekM43Dhs1; "
    "ywguid=120096249566; "
    "e1=%7B%22l6%22%3A%22%22%2C%22l7%22%3A%22%22%2C%22l1%22%3A2%2C%22l3%22%3A%22%22%2C%22pid%22%3A%22qd_p_qidian%22%2C%22eid%22%3A%22qd_H_Search%22%7D; "
    "e2=%7B%22l6%22%3A%22%22%2C%22l7%22%3A%22%22%2C%22l1%22%3A3%2C%22l3%22%3A%22%22%2C%22pid%22%3A%22qd_p_qidian%22%2C%22eid%22%3A%22qd_A1001%22%7D; "
    "Hm_lpvt_f00f67093ce2f38f215010b699629083=1775875641; "
    "traffic_utm_referer=https%3A%2F%2Fwww.google.com%2F; "
    "se_ref=; "
    "w_tsfp=ltvuV0MF2utBvS0Q7q/hk02pHj8vcD84h0wpEaR0f5thQLErU5mC1I59uMz/OH3b58xnvd7DsZoyJTLYCJI3dwNFRJjAddoY3liRloAm34oXAEQxF83fDAMede987jZHfnhCNxS00jA8eIUd379yilkMsyN1zap3TO14fstJ019E6KDQmI5uDW3HlFWQRzaLbjcMcuqPr6g18L5a5TiK5V//K1h2BexHg0yX1isZDSpx5kC9cO5ePU6pJ8f8SqA="
)

REVIEW_API = "https://www.qidian.com/webcommon/chapterreview/reviewlist"

# 输出目录
OUTPUT_DIR = Path("qidian_output")
OUTPUT_DIR.mkdir(exist_ok=True)

# 进度文件 (断点续传)
PROGRESS_FILE = OUTPUT_DIR / f"book_{BOOK_ID}_progress.json"


# ====================================================================
#  请求工具
# ====================================================================

def make_headers(chapter_id):
    return {
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Connection": "keep-alive",
        "Referer": f"https://www.qidian.com/chapter/{BOOK_ID}/{chapter_id}/",
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-origin",
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/146.0.0.0 Safari/537.36"
        ),
        "sec-ch-ua": '"Chromium";v="146", "Not-A.Brand";v="24", "Google Chrome";v="146"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"macOS"',
        "Cookie": COOKIE_STRING,
        "X-D": "0",
        "X-Yuew-sign": SIGN_VALUE,
        "X-Yuew-time": SIGN_TIME,
    }


def api_get(url, params, headers, retries=3):
    for attempt in range(retries):
        try:
            resp = requests.get(url, headers=headers, params=params, timeout=15)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            if attempt < retries - 1:
                time.sleep(2)
            else:
                print(f"    [错误] {e}")
                return None


# ====================================================================
#  第一步: 获取全书章节列表
# ====================================================================

def get_chapter_list(book_id):
    """从书籍目录页获取所有章节ID和名称"""
    print("正在获取章节目录...")

    # 方法1: 通过目录API
    catalog_url = f"https://www.qidian.com/ajax/book/category"
    params = {"bookId": book_id, "_csrfToken": CSRF_TOKEN}
    headers = make_headers(0)
    headers["Referer"] = f"https://www.qidian.com/book/{book_id}/"

    result = api_get(catalog_url, params, headers)
    if result and result.get("code") == 0:
        chapters = []
        data = result.get("data", {})
        # 目录通常按卷(volume)组织
        volumes = data.get("vs", []) or data.get("volumes", [])
        for vol in volumes:
            vol_name = vol.get("vN", "") or vol.get("volumeName", "")
            for ch in vol.get("cs", []) or vol.get("chapters", []):
                ch_id = ch.get("id") or ch.get("cid") or ch.get("chapterId")
                ch_name = ch.get("cN") or ch.get("chapterName") or ch.get("name")
                ch_index = ch.get("cI") or ch.get("chapterIndex")
                if ch_id:
                    chapters.append({
                        "chapterId": int(ch_id),
                        "chapterName": ch_name or "",
                        "volumeName": vol_name,
                        "chapterIndex": ch_index,
                    })
        if chapters:
            print(f"  ✓ 通过API获取到 {len(chapters)} 章")
            return chapters

    # 方法2: 解析书籍页面HTML
    print("  API方式失败，尝试解析HTML页面...")
    try:
        page_url = f"https://www.qidian.com/book/{book_id}/"
        resp = requests.get(page_url, headers={
            "User-Agent": headers["User-Agent"],
            "Cookie": COOKIE_STRING,
        }, timeout=15)
        html = resp.text

        # 匹配章节链接: /chapter/1979049/32789820/
        pattern = rf'/chapter/{book_id}/(\d+)/'
        matches = re.findall(pattern, html)
        # 去重保持顺序
        seen = set()
        chapter_ids = []
        for m in matches:
            if m not in seen:
                seen.add(m)
                chapter_ids.append(int(m))

        if chapter_ids:
            chapters = [{"chapterId": cid, "chapterName": f"章节{i+1}",
                         "volumeName": "", "chapterIndex": i+1}
                        for i, cid in enumerate(chapter_ids)]
            print(f"  ✓ 从HTML提取到 {len(chapters)} 章")
            return chapters
    except Exception as e:
        print(f"  HTML解析失败: {e}")

    # 方法3: 手动从第一章开始找
    print("  ✗ 自动获取失败")
    return None


# ====================================================================
#  第二步: 采集评论
# ====================================================================

def fetch_reviews(chapter_id, segment_id, page=1, page_size=50):
    params = {
        "bookId": BOOK_ID,
        "chapterId": chapter_id,
        "page": page,
        "pageSize": page_size,
        "segmentId": segment_id,
        "type": 2,
        "_csrfToken": CSRF_TOKEN,
    }
    return api_get(REVIEW_API, params, make_headers(chapter_id))


def collect_segment(chapter_id, segment_id):
    """收集一个段落的全部评论"""
    all_reviews = []
    page = 1

    while True:
        result = fetch_reviews(chapter_id, segment_id, page, 50)
        if not result or result.get("code") != 0:
            break

        data = result["data"]
        reviews = data.get("list", [])
        total = data.get("total", 0)
        is_end = data.get("isEnd", 1)

        for r in reviews:
            r["_segmentId"] = segment_id
            r["_chapterId"] = chapter_id
        all_reviews.extend(reviews)

        if is_end == 1 or not reviews or len(all_reviews) >= total:
            break

        page += 1
        time.sleep(0.4)

    return all_reviews


def collect_chapter(chapter_id, chapter_name=""):
    """采集一个章节的全部段评"""
    all_reviews = []
    empty_streak = 0

    for seg_id in range(1, 500):
        # 探测
        result = fetch_reviews(chapter_id, seg_id, 1, 1)
        if not result or result.get("code") != 0:
            empty_streak += 1
            if empty_streak >= 15:
                break
            continue

        total = result["data"].get("total", 0)
        if total == 0:
            empty_streak += 1
            if empty_streak >= 15:
                break
            continue

        empty_streak = 0
        seg_reviews = collect_segment(chapter_id, seg_id)
        all_reviews.extend(seg_reviews)
        time.sleep(0.3)

    return all_reviews


# ====================================================================
#  进度管理 (断点续传)
# ====================================================================

def load_progress():
    if PROGRESS_FILE.exists():
        with open(PROGRESS_FILE, "r") as f:
            return json.load(f)
    return {"completed_chapters": [], "total_reviews": 0}


def save_progress(progress):
    with open(PROGRESS_FILE, "w") as f:
        json.dump(progress, f)


# ====================================================================
#  保存结果
# ====================================================================

def append_to_csv(reviews, csv_path):
    """追加写入CSV"""
    if not reviews:
        return

    keys = [
        "_chapterId", "_segmentId", "content", "createTime",
        "likeCount", "dislikeCount", "authorReview", "authorReply",
        "level", "guid", "avatar", "essenceStatus", "isTop",
        "cbid", "ccid", "createTimestamp",
    ]
    # 收集所有字段
    all_keys = set()
    for r in reviews:
        all_keys.update(r.keys())
    for k in sorted(all_keys):
        if k not in keys:
            keys.append(k)

    file_exists = csv_path.exists()
    with open(csv_path, "a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        if not file_exists:
            writer.writeheader()
        writer.writerows(reviews)


# ====================================================================
#  主程序
# ====================================================================

if __name__ == "__main__":
    print("=" * 60)
    print(f"  赘婿 (ID:{BOOK_ID}) 全书段评采集")
    print("=" * 60)

    # ---- 连通性测试 ----
    print("\n[测试] 验证Cookie有效性...")
    test = fetch_reviews(32789820, 1, 1, 1)
    if not test or test.get("code") != 0 or test["data"].get("total", 0) == 0:
        print("✗ Cookie或签名已失效！请重新获取")
        print(f"  返回: {test}")
        exit(1)
    print("✓ Cookie有效\n")

    # ---- 获取章节列表 ----
    chapters = get_chapter_list(BOOK_ID)
    if not chapters:
        print("\n自动获取目录失败，请手动提供")
        print("打开: https://www.qidian.com/book/1979049/")
        print("把目录页的网址截图发给我")
        exit(1)

    print(f"\n全书共 {len(chapters)} 章")
    print(f"第1章: {chapters[0]}")
    print(f"最后章: {chapters[-1]}")

    # ---- 加载进度 ----
    progress = load_progress()
    done_ids = set(progress["completed_chapters"])
    print(f"已完成: {len(done_ids)} 章")

    remaining = [ch for ch in chapters if ch["chapterId"] not in done_ids]
    print(f"待采集: {len(remaining)} 章\n")

    # ---- 全书CSV文件 ----
    all_csv = OUTPUT_DIR / f"book_{BOOK_ID}_all_reviews.csv"

    # ---- 逐章采集 ----
    grand_total = progress["total_reviews"]

    for i, ch in enumerate(remaining):
        ch_id = ch["chapterId"]
        ch_name = ch.get("chapterName", "")

        print(f"\n{'─'*50}")
        print(f"[{len(done_ids)+1}/{len(chapters)}] "
              f"章节 {ch_id}: {ch_name}")
        print(f"{'─'*50}")

        # 采集
        reviews = collect_chapter(ch_id, ch_name)

        if reviews:
            # 给每条评论加上章节名
            for r in reviews:
                r["_chapterName"] = ch_name

            # 保存单章JSON
            ch_json = OUTPUT_DIR / f"ch_{ch_id}.json"
            with open(ch_json, "w", encoding="utf-8") as f:
                json.dump(reviews, f, ensure_ascii=False, indent=2)

            # 追加到全书CSV
            append_to_csv(reviews, all_csv)

            grand_total += len(reviews)
            print(f"  ✓ 本章 {len(reviews)} 条 | 全书累计 {grand_total} 条")
        else:
            print(f"  - 本章无评论")

        # 记录进度
        done_ids.add(ch_id)
        progress["completed_chapters"] = list(done_ids)
        progress["total_reviews"] = grand_total
        save_progress(progress)

        # 章节间延迟
        time.sleep(1)

    # ---- 完成 ----
    print(f"\n{'='*60}")
    print(f"  ✅ 全书采集完成!")
    print(f"  总章数: {len(chapters)}")
    print(f"  总评论: {grand_total}")
    print(f"  CSV文件: {all_csv}")
    print(f"{'='*60}")
