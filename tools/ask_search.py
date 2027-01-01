# -*- coding: utf-8 -*-
r"""Retrieval answering path for the ask chain.

Extracted from ask.py. Flags and search_merged stay on the ask module so
existing switches (`ask.USE_MERGE = True`) and probes keep working.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from route_llm import rewrite_query, rewrite_query_alt
from llm import LLMError

# ══════════════════════════════════════════════════════════
#  执行层:走检索的题
# ══════════════════════════════════════════════════════════
def retrieve(con, kw, periods=None, k=5):
    """按【给定的检索词】检索一次,并把来源、多版本说明一起组装好。

    ═══ 为什么把它从 answer_search 里抽出来(第 12 课)═══
        循环要能"换个检索词重走一遍" —— 而重走那一段【和第一遍是同一件事】。
        ★ 复制一份 = 两处迟早不一致。这个项目为此栽过好几次
          (最典型的是 ask.py 那个 [:120]:同一段逻辑只在一处截断)。

    ★ 它【只认检索词】,不认问句 —— 所以调用方得先把问句改写好。
      这么分是为了让"换词重走"能直接复用:换的是词,别的都不动。
    """
    import ask
    hits = (ask.search_merged(con, kw, k=k, periods=periods) if ask.USE_MERGE
            else ask.search_multi(con, kw, k=k, periods=periods))
    src = [f"{h['chunk_id']} = {h['期次']} 第 {h['页码']} 页" for h in hits]

    from page_versions import versions, describe
    # ★★ 只在【问句没有指定期次】时才查多版本。
    #   为什么(我第一版忘了这个条件,分数从 91.7% 掉到 78.3%):
    #     用户说了期次(「2024Q2的变更说明」)就知道他要哪一期,
    #     版本说明对他是噪声;而「这个服务测评是什么情况」没期次,
    #     版本说明才是他要的。
    #   **同一件事,对一类问题是答案,对另一类是噪声。**
    notes = []
    for pg in (sorted({h["页码"] for h in hits}) if not periods else []):
        #  ★★ 页类型要一路传下去 —— 见 page_versions.versions() 的注释。
        #     实测:2025Q4 那份 PDF 页结构不同,它的 P12 是【数据页】(分数表),
        #     而别的期的 P12 是【叙述页】。不传页类型的话,
        #     那张分数表会被当成"P12 的另一个版本"混进说明里 —— 题39 因此从满分掉到 0。
        _hit = next((h for h in hits if h["页码"] == pg), None)
        _t = con.execute("SELECT 页类型 FROM chunk WHERE chunk_id=?",
                         (_hit["chunk_id"],)).fetchone() if _hit else None
        _pt = _t[0] if _t else None
        vs = versions(con, pg, _pt)
        if len(vs) <= 1:
            continue                      # 只有一版 → 不啰嗦
        notes.append(describe(con, pg, _pt))
        have = {s.split(" ")[0] for s in src}
        for pers, _, _ in vs:             # ★ 每个版本的代表期进来源
            cid = f"{pers[0]}-P{pg:02d}"
            if cid not in have:
                src.append(f"{cid} = {pers[0]} 第 {pg} 页")
                have.add(cid)
    return hits, src, notes


def 零条时换词(con, q, periods, hits, src, page_notes, kw):
    """★ 检索回来 0 条时,换个检索词重走。返回 (hits, src, page_notes, kw, 日志)。

    ══════════════════════════════════════════════════════════════════
    ★★★★★ 2026-10-01:从 ask() 里抽出来 —— 因为 agent 那条路也要它
    ══════════════════════════════════════════════════════════════════
    【为什么】
        agent 那条路的检索走 `_查原文` → `answer_search`,而【这个循环
        原来只在 ask 的检索分支里】——
        ★ 实测:题51 在 ask 上修好了(换词第1次取回 2024Q2-P14),
          而 agent 上还是「答不出」。
        ★★ 又是"同一条规则只装一条路"。
    【★ 而它不是新写的:一个字的行为都没改,只是从 ask() 里搬出来】
    【⚠ 触发条件是【硬判据】:len(hits)==0 —— 代码一眼可查,不靠判分。
       别的"检索不够好"没有硬判据,所以不放进来。】
    """
    日志 = []
    import ask
    if not (ask.USE_LOOP and not hits):
        return hits, src, page_notes, kw, 日志
    tried = [kw]
    for _att in range(1, ask.MAX_LOOP + 1):
        try:
            kw2 = rewrite_query_alt(q, tried)
        except LLMError:
            日志.append("换词循环:模型没连上,停")
            break
        if not kw2 or kw2 in tried:
            日志.append(f"换词第{_att}次:它又写出了「{kw2}」,停")
            break
        tried.append(kw2)
        h2, s2, n2 = retrieve(con, kw2, periods=periods, k=ask.SEARCH_K)
        日志.append(f"换词第{_att}次:「{kw2}」→ {len(h2)} 条")
        if h2:
            return h2, s2, n2, kw2, 日志
    return hits, src, page_notes, kw, 日志


def answer_search(con, q, k=5, periods=None):
    """叙述型。返回 (命中的 chunk, 来源, 查询词, 多版本说明列表)。

    ═══ 这一路比第 5 课刚建时多做了一步「改写」 ═══
        不做改写时是【把整句问句丢进去搜】:"报告的测评指标为什么调整过" → 0 条
        看起来像"知识库没有",其实是"检索方式不对"。四个原因叠在一起:
            整句短语匹配 / 词不对(调整 vs 变更) / 2 字词搜不了 / k 太小
        现在:先让大模型把问句改写成关键词,再【按空格拆开分别搜】。
        改写结果一起返回 —— 不然"为什么搜出来是这几个"就又是一笔糊涂账。

    ═══ ★ periods 是从上面【传进来的】,不是在这里重新判的 ═══
        调用方 ask() 已经算好了 periods = find_periods(q)。
        这里再判一次 = 同一个判断写两遍 —— 两处迟早会不一致。

        ⚠ 传进来的 periods 可能是空集(题 39 就没有期次)。
          空集【不等于】"不过滤是错的",是【有意不过滤】,
          理由写在 build_search.search() 的 docstring 里,别改。

    ═══ ★★ 第 8 课挖出来的【根因】:同一页的多期 ═══
        见 tools/page_versions.py 的文件头。一句话:
            **库里 83% 的内容是"同一页在多个期"的重复,
              而检索把它们当成【互相独立的候选】。**

        后果(五个症状,一个根):
            #39 只取到 9 条里的 1 条      → 多版本不可见
            #42 取到两期的同一页拼在一起  → 跨期矛盾
            #48/#51/#52 P07 有 9 条,每条都在竞争 → 一页占 3 个名额,把真答案页挤掉
            期次污染 37%                 → 同一个根

        所以检索回来之后【多做一步】:命中的页码有没有多个版本?
        ⚠ 这一步【不靠大模型】—— 是查询 + 精确比对(page_versions),
          硬的、可核的、不会编的。而它补的正是"程序不知道有多页"这件事。

        ⚠ 多版本时,【每个版本的代表期也进来源】—— 因为系统确实用到了它们。
          不然"我知道有多个版本"这句话,在来源里找不到证据。
    """
    try:
        kw = rewrite_query(q)
    except LLMError:
        # 模型没连上,退回整句搜。会搜不到,但【是看得见的搜不到】,不是静默失败。
        kw = q
    #  ═══ ★★★ 2026-09-23:把【期次形态的词】从检索词里剔掉 ═══
    #  【为什么 —— 实测抓到的,而它让一整页挤不进来】
    #      问「2025Q4 报告里,测评指标为什么调整过」
    #      改写出来的词:「2025Q4 测评指标 调整 变更」
    #      ★ 分开搜:
    #          '2025Q4'   → 那一期的【前 5 页】(P07/P19/P20/P18/P21)
    #          '测评指标'  → 【只有 P04】  ← 它才是该被搜到的那页
    #      ★★ 而合并之后,那 5 个名额【被"2025Q4"占满了】—— P04 挤不进来。
    #      ★★★ 根因:「2025Q4」有【两个身份】——
    #             · 期次【过滤条件】:已经用在 periods 上了
    #             · 检索【关键词】:而它几乎命中那一期所有页
    #           两个身份打架,而"过滤"那个才是它该干的活。
    #
    #  ⚠ 剔掉是安全的:periods 过滤【已经保证了只查那一期】,
    #    所以期次作为检索词是多余的 —— 而且有害。
    #  ⚠⚠ 但如果剔完【一个词都不剩】,那就用原来的 —— 宁可多搜,不要搜不了。
    词 = [w for w in str(kw).split() if not re.fullmatch(r'\d{4}Q\d', w)]
    if 词 and len(词) < len(str(kw).split()):
        kw = " ".join(词)

    # ★ 第 9 课第二节的一行开关。关着 = 只用关键词(第 5 课以来一直的行为)。
    # ★★ 第 12 课:检索那一段抽成 retrieve() 了 —— 因为循环要能"换个词重走",
    #     而重走的那一段【和第一遍是同一件事】。复制一份 = 两处迟早不一致。
    hits, src, notes = retrieve(con, kw, periods=periods, k=k)
    return hits, src, kw, notes

