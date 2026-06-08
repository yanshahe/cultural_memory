import requests
import json
import time
import csv
from pathlib import Path

# ====================================================================
#  配置区
# 🌟注意事项：目前的逻辑只采取主评论，如果是对主评论的回复没有采集，比如“加1”；本研究采集章节段评的主评论（root-level comments），未包含回复（nested replies），因为主评论直接反映读者对章节内容的即时情感反应，而回复多为读者间的社交互动，与本研究关注的章节情绪感知不直接相关。
# ====================================================================
BOOK_ID = 1979049
CHAPTER_ID = 32789807
CHAPTER_NUM = 1

CSRF_TOKEN = "53d02627-1b0e-421b-a423-934a03eded68"
SIGN_VALUE = "ab61df1f490f4fd59d292127ee9b5994"
SIGN_TIME  = "1775876788"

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

API_URL = "https://www.qidian.com/webcommon/chapterreview/reviewlist"
OUTPUT_DIR = Path(__file__).parent / "qidiancommentoutput"


# ====================================================================
#  请求工具
# ====================================================================

def make_headers():
    return {
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Connection": "keep-alive",
        "Referer": f"https://www.qidian.com/chapter/{BOOK_ID}/{CHAPTER_ID}/",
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

HEADERS = make_headers()


def fetch_reviews(segment_id, page=1, page_size=50):
    params = {
        "bookId": BOOK_ID,
        "chapterId": CHAPTER_ID,
        "page": page,
        "pageSize": page_size,
        "segmentId": segment_id,
        "type": 2,
        "_csrfToken": CSRF_TOKEN,
    }
    try:
        resp = requests.get(API_URL, headers=HEADERS, params=params, timeout=15)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        print(f"  [错误] {e}")
        return None


# ====================================================================
#  采集逻辑
# ====================================================================

def seg_label(seg_id):
    return "标题" if seg_id == -1 else f"段{seg_id}"


def collect_segment(segment_id):
    all_reviews = []
    page = 1

    while True:
        result = fetch_reviews(segment_id, page, 50)
        if not result or result.get("code") != 0:
            break

        data = result["data"]
        reviews = data.get("list", [])
        total = data.get("total", 0)
        is_end = data.get("isEnd", 1)

        for r in reviews:
            r["_segmentId"] = segment_id
        all_reviews.extend(reviews)

        print(f"    {seg_label(segment_id)} 第{page}页: +{len(reviews)}条 "
              f"(已获取{len(all_reviews)}/{total})")

        if is_end == 1 or not reviews or len(all_reviews) >= total:
            break

        page += 1
        time.sleep(0.5)

    return all_reviews, total if all_reviews else 0


def collect_chapter():
    all_reviews = []
    total_expected = 0   # API 声称的总数之和
    empty_streak = 0

    # ★ 从 -1 开始（标题评论），跳过 0（会报错）
    seg_ids = [-1] + list(range(1, 500))

    for seg_id in seg_ids:
        # 探测
        result = fetch_reviews(seg_id, 1, 1)
        if not result or result.get("code") != 0:
            if seg_id >= 1:
                empty_streak += 1
                if empty_streak >= 15:
                    print(f"  连续{empty_streak}个空段，结束")
                    break
            continue

        total = result["data"].get("total", 0)
        if total == 0:
            if seg_id >= 1:
                empty_streak += 1
                if empty_streak >= 15:
                    print(f"  连续{empty_streak}个空段，结束")
                    break
            continue

        empty_streak = 0
        print(f"\n  ▸ {seg_label(seg_id)}: {total}条评论")
        total_expected += total

        seg_reviews, _ = collect_segment(seg_id)
        all_reviews.extend(seg_reviews)
        time.sleep(0.3)

    return all_reviews, total_expected


# ====================================================================
#  保存结果
# ====================================================================

def save_results(reviews):
    if not reviews:
        print("没有评论")
        return

    OUTPUT_DIR.mkdir(exist_ok=True)
    name_prefix = f"第{CHAPTER_NUM}章_{CHAPTER_ID}"

    # JSON
    jf = OUTPUT_DIR / f"{name_prefix}_reviews.json"
    with open(jf, "w", encoding="utf-8") as f:
        json.dump(reviews, f, ensure_ascii=False, indent=2)
    print(f"✓ JSON: {jf}")

    # CSV
    cf = OUTPUT_DIR / f"{name_prefix}_reviews.csv"
    keys = ["_segmentId", "content", "createTime", "likeCount",
            "dislikeCount", "authorReview", "level", "guid"]
    all_keys = set()
    for r in reviews:
        all_keys.update(r.keys())
    for k in sorted(all_keys):
        if k not in keys:
            keys.append(k)

    with open(cf, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        w.writerows(reviews)
    print(f"✓ CSV:  {cf}")


# ====================================================================
#  主程序
# ====================================================================

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print(f"  起点段评采集 · 第{CHAPTER_NUM}章 (ID:{CHAPTER_ID})")
    print("=" * 60)

    # 验证签名
    print("\n[检查] 验证签名...")
    test = fetch_reviews(-1, 1, 1)
    if not test or test.get("code") != 0:
        print("✗ 签名失效！")
        exit(1)
    title_total = test["data"].get("total", 0)
    print(f"✓ 签名有效 · 标题段有 {title_total} 条评论\n")

    # 采集
    reviews, expected = collect_chapter()

    print(f"\n{'='*60}")
    print(f"  第{CHAPTER_NUM}章 采集完成")
    print(f"  API声称总数: {expected}")
    print(f"  实际采集到:  {len(reviews)}")
    if expected > len(reviews):
        print(f"  差距:        {expected - len(reviews)} (type=2热门排序的截断)")
    print(f"{'='*60}")

    save_results(reviews)
