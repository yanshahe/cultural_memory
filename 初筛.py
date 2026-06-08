import pandas as pd
import re
from collections import Counter

import re
from pathlib import Path



import pandas as pd
import re
from collections import Counter

# ============================================================
# 1. 读取数据
# ============================================================
df = pd.read_csv("/Users/hys/Desktop/digital projects/CulturalMemory/chapter1.csv", encoding="utf-8")

df.columns = df.columns.str.strip()  # 去掉列名空格
df['content'] = df['content'].astype(str).str.strip()

print(f"总评论数: {len(df)}")
print(f"示例评论:\n{df['content'].head(10).tolist()}")

# ============================================================
# 2. 构建种子关键词表（分层级）
# ============================================================

# A层：直接提及历史真实性
layer_A = [
    "考据", "考证", "历史BUG", "历史bug", "穿帮", "不符合史实", "历史错误",
    "朝代混乱", "时代错误", "架空", "半架空", "正史", "野史",
    "历史背景", "朝代背景", "真实历史", "历史还原", "还原度",
    "史实", "历史细节", "历史常识", "历史知识", "查过资料", "做过功课",
    "历史功底", "考古", "典故", "出处", "有据可查", "于史有据",
    "历史硬伤", "常识错误", "不合史实", "魔改历史", "篡改历史",
    "尊重历史", "历史考证", "有考据", "没考据"
]

# B层：评价古代氛围/质感
layer_B = [
    "古色古香", "古风", "古韵", "代入感", "沉浸感", "质感",
    "厚重感", "历史感", "年代感", "出戏", "违和", "现代感太重",
    "穿越感", "像现代人", "不像古人", "古人说话", "古代氛围",
    "古意", "古典", "古朴", "韵味", "原汁原味", "还原古代",
    "仿古", "复古", "有味道", "像穿越者", "现代思维",
    "现代人的想法", "现代逻辑", "用现代", "太现代"
]

# C层：涉及具体历史知识/制度
layer_C = [
    "官制", "科举", "嫡庶", "品级", "后宫制度", "礼制", "服饰",
    "称谓", "避讳", "尊卑", "嫡长子", "三省六部", "内阁", "军机处",
    "丞相", "宰相", "太监", "宦官", "诰命", "嫡妻", "平妻", "妾室",
    "府兵", "募兵", "科考", "乡试", "会试", "殿试", "秀才", "举人",
    "进士", "翰林", "六部", "九品", "封地", "藩王", "世家", "门阀",
    "士族", "寒门", "庶族", "宗族", "氏族", "家法", "族规",
    "银两", "铜钱", "银子", "纹银", "制度", "律法", "刑罚",
    # 朝代名（当讨论具体朝代对应关系时）
    "像宋朝", "像唐朝", "像明朝", "像清朝", "像汉朝",
    "宋代", "唐代", "明代", "清代", "汉代", "元代",
    "北宋", "南宋", "靖康", "武周"
]

# D层：元讨论（对真实性标准本身的讨论）
layer_D = [
    "较真", "杠精", "看个爽文", "别苛求", "又不是历史书",
    "当小说看", "不用较真", "没必要较真", "认真你就输了",
    "参考了", "以.*为原型", "以.*为背景", "影射", "映射",
    "对号入座", "原型是", "原型就是", "照搬", "套用",
    "作者做了功课", "作者没查", "作者不懂", "百度一下",
    "查都不查", "随便写的", "乱写", "胡编", "瞎编",
    "不考据", "懒得考据", "考据党", "历史党", "细节控"
]

# E层：直接与本书"武朝"世界观相关的讨论
layer_E = [
    "武朝", "靖平", "金国", "女真", "完颜", "岳飞",
    "秦桧", "北伐", "南迁", "偏安", "临安",
    "像靖康", "靖康之耻", "北宋灭亡", "南宋",
    "竹记", "苏家", "江宁", "汴梁", "汴京"
]

# ============================================================
# 3. 构建匹配函数
# ============================================================

def match_keywords(text, keyword_list):
    """返回文本中匹配到的关键词列表"""
    matched = []
    for kw in keyword_list:
        if ".*" in kw:
            # 正则匹配
            if re.search(kw, text):
                matched.append(kw)
        else:
            if kw in text:
                matched.append(kw)
    return matched

def classify_review(text):
    """
    对单条评论进行分层匹配
    返回: (matched_layers, all_matched_keywords, relevance_score)
    """
    results = {}
    score = 0
    
    a_matches = match_keywords(text, layer_A)
    b_matches = match_keywords(text, layer_B)
    c_matches = match_keywords(text, layer_C)
    d_matches = match_keywords(text, layer_D)
    e_matches = match_keywords(text, layer_E)
    
    if a_matches:
        results['A_直接历史真实性'] = a_matches
        score += 3 * len(a_matches)  # A层权重最高
    if b_matches:
        results['B_古代氛围质感'] = b_matches
        score += 2 * len(b_matches)
    if c_matches:
        results['C_具体历史知识'] = c_matches
        score += 1.5 * len(c_matches)
    if d_matches:
        results['D_元讨论'] = d_matches
        score += 2.5 * len(d_matches)
    if e_matches:
        results['E_本书世界观'] = e_matches
        score += 1 * len(e_matches)
    
    return results, score

# ============================================================
# 4. 执行初筛
# ============================================================

print("\n正在进行关键词初筛...")

# 存储结果
screening_results = []

for idx, row in df.iterrows():
    content = str(row['content'])
    matched_layers, score = classify_review(content)
    
    if score > 0:  # 有任何匹配
        screening_results.append({
            'index': idx,
            'content': content,
            'createTime': row.get('createTime', ''),
            'likeCount': row.get('likeCount', 0),
            'nickName': row.get('nickName', ''),
            'matched_layers': str(matched_layers),
            'relevance_score': score,
            'num_layers_matched': len(matched_layers),
        })

result_df = pd.DataFrame(screening_results)
result_df = result_df.sort_values('relevance_score', ascending=False)

print(f"\n========== 初筛结果 ==========")
print(f"总评论数: {len(df)}")
print(f"初筛命中数: {len(result_df)}")
print(f"命中率: {len(result_df)/len(df)*100:.2f}%")

# ============================================================
# 5. 分层统计
# ============================================================

print(f"\n========== 分层命中统计 ==========")

layer_counts = {'A': 0, 'B': 0, 'C': 0, 'D': 0, 'E': 0}
all_matched_kws = []

for _, row in result_df.iterrows():
    layers_str = row['matched_layers']
    for layer_key in ['A_直接历史真实性', 'B_古代氛围质感', 'C_具体历史知识', 'D_元讨论', 'E_本书世界观']:
        if layer_key in layers_str:
            layer_counts[layer_key[0]] += 1

for layer, count in layer_counts.items():
    layer_names = {
        'A': '直接历史真实性', 'B': '古代氛围/质感',
        'C': '具体历史知识', 'D': '元讨论', 'E': '本书世界观'
    }
    print(f"  {layer}层 ({layer_names[layer]}): {count} 条")

# ============================================================
# 6. 展示高相关度评论（Top examples）
# ============================================================

print(f"\n========== 高相关度评论 Top 20 ==========")
for i, (_, row) in enumerate(result_df.head(20).iterrows()):
    print(f"\n--- #{i+1} (score={row['relevance_score']}) ---")
    print(f"  内容: {row['content'][:150]}...")
    print(f"  匹配: {row['matched_layers']}")
    print(f"  点赞: {row['likeCount']}  时间: {row['createTime']}")

# ============================================================
# 7. 按相关度分档
# ============================================================

print(f"\n========== 相关度分档 ==========")

high = result_df[result_df['relevance_score'] >= 5]
medium = result_df[(result_df['relevance_score'] >= 2) & (result_df['relevance_score'] < 5)]
low = result_df[result_df['relevance_score'] < 2]

print(f"  高相关 (score >= 5): {len(high)} 条")
print(f"  中相关 (2 <= score < 5): {len(medium)} 条")
print(f"  低相关 (score < 2): {len(low)} 条")

# ============================================================
# 8. 导出结果
# ============================================================

# 导出所有命中评论
result_df.to_csv("screened_historical_discourse.csv", index=False, encoding="utf-8-sig")

# 导出高相关评论（优先人工检查）
high.to_csv("screened_HIGH_relevance.csv", index=False, encoding="utf-8-sig")

# 导出中相关评论
medium.to_csv("screened_MEDIUM_relevance.csv", index=False, encoding="utf-8-sig")

print(f"\n已导出文件:")
print(f"  - screened_historical_discourse.csv (全部命中)")
print(f"  - screened_HIGH_relevance.csv (高相关，优先人工审核)")
print(f"  - screened_MEDIUM_relevance.csv (中相关)")

# ============================================================
# 9. 关键词命中频次统计
# ============================================================

print(f"\n========== 关键词命中频次 Top 30 ==========")

keyword_counter = Counter()
for _, row in result_df.iterrows():
    content = row['content']
    all_keywords = layer_A + layer_B + layer_C + layer_D + layer_E
    for kw in all_keywords:
        if ".*" not in kw and kw in content:
            keyword_counter[kw] += 1
        elif ".*" in kw and re.search(kw, content):
            keyword_counter[kw] += 1

for kw, count in keyword_counter.most_common(30):
    print(f"  {kw}: {count} 次")

# ============================================================
# 10. 生成初筛报告
# ============================================================

report = f"""
================================================================
        历史真实性话语初筛报告
================================================================

数据源: chapter1.csv
总评论数: {len(df)}
初筛命中数: {len(result_df)}
命中率: {len(result_df)/len(df)*100:.2f}%

分档统计:
  高相关 (score >= 5): {len(high)} 条
  中相关 (2 <= score < 5): {len(medium)} 条  
  低相关 (score < 2): {len(low)} 条

分层命中:
  A层 (直接历史真实性): {layer_counts['A']} 条
  B层 (古代氛围/质感): {layer_counts['B']} 条
  C层 (具体历史知识): {layer_counts['C']} 条
  D层 (元讨论): {layer_counts['D']} 条
  E层 (本书世界观): {layer_counts['E']} 条

关键词命中频次 Top 10:
{chr(10).join([f'  {kw}: {count} 次' for kw, count in keyword_counter.most_common(10)])}

================================================================
下一步建议:
1. 优先人工审核 screened_HIGH_relevance.csv
2. 标注类别: [真实性肯定/真实性质疑/氛围评价/元讨论/误报]
3. 基于人工标注结果，调整关键词表
4. 考虑用LLM对中/低相关评论做二次筛选
================================================================
"""

with open("screening_report.txt", "w", encoding="utf-8") as f:
    f.write(report)

print(report)
