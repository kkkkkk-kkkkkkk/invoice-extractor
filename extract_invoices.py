"""r184 弹药包 10 —— PDF 发票/单据批量抽取 → 一个 Excel（含明细行）+ 准确率自校验

用法：
  python tools\\r184_pdf_extract.py <PDF目录> <输出.xlsx> [--truth invoices.csv] [--html 预览.html]

做的事：
  1. 扫目录里所有 .pdf，逐页取文本（PyMuPDF，不依赖 OCR）
  2. 抽表头字段：invoice no / date / vendor / currency / subtotal / tax / total
  3. 抽明细行：描述 / 数量 / 单价 / 金额（按 "Description→Qty→Unit Price→Amount" 四段一组切）
  4. 输出两张表：表头汇总（一单一行）、明细行（一行一条商品，带来源文件名与页码）
  5. 给了 --truth 就逐单对账，算字段级准确率，写进 stat.json

量化口径：文件数、页数、抽取字段数、明细行数、准确率、耗时、每页毫秒
"""
import argparse
import csv
import json
import os
import re
import sys
import time

import pymupdf


RE_INV = re.compile(r'Invoice\s*No[.:]?\s*([A-Za-z0-9\-/]+)', re.I)
RE_DATE = re.compile(r'Invoice\s*Date[.:]?\s*([0-9]{4}-[0-9]{2}-[0-9]{2})', re.I)
RE_CUR = re.compile(r'Currency[.:]?\s*([A-Z]{3})', re.I)
RE_SUB = re.compile(r'Subtotal\s*\$?\s*([0-9][0-9,]*\.?[0-9]*)', re.I)
RE_TAX = re.compile(r'Tax\s*\(?[^)\n]*\)?\s*\$?\s*([0-9][0-9,]*\.?[0-9]*)', re.I)
RE_TOT = re.compile(r'Total\s*Due\s*\$?\s*([0-9][0-9,]*\.?[0-9]*)', re.I)
# 货币符号可能是 $ £ € ¥，也可能是字体缺字后渲染出来的替代符（如 ·），因此放开前导字符
RE_MONEY = re.compile(r'^[^\d\s]{0,1}\s*([0-9][0-9,]*\.?[0-9]{2})$')


def money(s):
    return float(s.replace(',', '')) if s else None


def amount_after(lines, *labels):
    """标签后面紧跟金额：同一行尾部或下一行；兼容 $ 与逗号千分位"""
    labels = [l.lower() for l in labels]
    for i, l in enumerate(lines):
        low = l.lower().rstrip(':').strip()
        if any(low == lb or low.startswith(lb) for lb in labels):
            rest = l
            for lb in labels:
                idx = rest.lower().find(lb)
                if idx >= 0:
                    rest = rest[idx + len(lb):]
            rest = re.sub(r'[\(\（][^\)\）]*[\)\）]', '', rest)   # 去掉 "(13%)" 这类税率
            m = re.search(r'([0-9][0-9,]*\.?[0-9]*)', rest)
            if m:
                return money(m.group(1))
            if i + 1 < len(lines):
                m = re.search(r'([0-9][0-9,]*\.?[0-9]*)', lines[i + 1])
                if m:
                    return money(m.group(1))
    return None


def parse_page(text):
    lines = [l.strip() for l in text.split('\n') if l.strip()]
    head = {}
    m = RE_INV.search(text)
    head['inv_no'] = m.group(1) if m else None
    m = RE_DATE.search(text)
    head['date'] = m.group(1) if m else None
    m = RE_CUR.search(text)
    head['currency'] = m.group(1) if m else None
    head['subtotal'] = amount_after(lines, 'subtotal')
    head['tax'] = amount_after(lines, 'tax')
    head['total'] = amount_after(lines, 'total due', 'total')
    head['vendor'] = lines[0] if lines else None

    # 明细行：找 "Amount" 列头之后、Subtotal 之前，每 4 行一组
    items = []
    try:
        start = next(i for i, l in enumerate(lines) if l.lower() == 'amount')
    except StopIteration:
        start = None
    if start is not None:
        end = next((i for i, l in enumerate(lines) if l.lower().startswith('subtotal')), len(lines))
        block = lines[start + 1:end]
        i = 0
        while i + 3 < len(block):
            desc, qty, unit, amt = block[i], block[i + 1], block[i + 2], block[i + 3]
            if RE_MONEY.match(unit) and RE_MONEY.match(amt) and re.match(r'^[0-9.]+$', qty):
                items.append({'desc': desc, 'qty': float(qty),
                              'unit_price': money(RE_MONEY.match(unit).group(1)),
                              'amount': money(RE_MONEY.match(amt).group(1))})
                i += 4
            else:
                i += 1
    return head, items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('out')
    ap.add_argument('--truth', default=None, help='标准答案 CSV，至少有 file/inv_no/date/vendor/total 列')
    ap.add_argument('--html', default=None)
    a = ap.parse_args()

    t0 = time.time()
    files = []
    if os.path.isdir(a.src):
        for root, _, fs in os.walk(a.src):
            files += [os.path.join(root, f) for f in sorted(fs) if f.lower().endswith('.pdf')]
    else:
        files = [a.src]
    if not files:
        sys.exit('没有 PDF: ' + a.src)

    heads, items_all, pages = [], [], 0
    fails = 0
    for f in files:
        base = os.path.basename(f)
        try:
            doc = pymupdf.open(f)
        except Exception:
            fails += 1
            continue
        for pno in range(doc.page_count):
            pages += 1
            text = doc[pno].get_text()
            h, its = parse_page(text)
            h['file'] = base
            h['page'] = pno + 1
            heads.append(h)
            for it in its:
                it['file'] = base
                it['page'] = pno + 1
                it['inv_no'] = h['inv_no']
                items_all.append(it)
        doc.close()

    # 写 Excel
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    import pandas as pd
    hcol = ['file', 'page', 'inv_no', 'date', 'vendor', 'currency', 'subtotal', 'tax', 'total']
    icol = ['file', 'page', 'inv_no', 'desc', 'qty', 'unit_price', 'amount']
    hdf = pd.DataFrame(heads).reindex(columns=hcol)
    idf = pd.DataFrame(items_all).reindex(columns=icol)
    with pd.ExcelWriter(a.out, engine='openpyxl') as w:
        hdf.to_excel(w, sheet_name='表头汇总', index=False)
        idf.to_excel(w, sheet_name='明细行', index=False)

    stat = {'文件数': len(files), '页数': pages, '打开失败': fails,
            '单据数': len(hdf), '明细行数': len(idf),
            '明细金额合计': round(float(pd.to_numeric(idf['amount'], errors='coerce').fillna(0).sum()), 2)}
    # 明细 vs 小计：明细金额之和应当等于各单 subtotal 之和（差额即漏抽的行）
    sub_sum = float(pd.to_numeric(hdf['subtotal'], errors='coerce').fillna(0).sum())
    stat['小计合计'] = round(sub_sum, 2)
    stat['明细/小计偏差'] = round(abs(sub_sum - stat['明细金额合计']), 2)
    stat['明细覆盖'] = '%.2f%%' % (100.0 * stat['明细金额合计'] / sub_sum) if sub_sum else 'n/a'
    # 单据内部勾稽：subtotal + tax 应当等于 total
    s3 = (pd.to_numeric(hdf['subtotal'], errors='coerce').fillna(0)
          + pd.to_numeric(hdf['tax'], errors='coerce').fillna(0)
          - pd.to_numeric(hdf['total'], errors='coerce').fillna(0))
    stat['勾稽通过数'] = '%d/%d' % (int((s3.abs() <= 0.02).sum()), len(hdf))

    # 准确率对账
    if a.truth and os.path.exists(a.truth):
        truth = {}
        with open(a.truth, encoding='utf-8-sig') as fh:
            for r in csv.DictReader(fh):
                truth[r['file']] = r
        fields = ['inv_no', 'date', 'vendor', 'total']
        ok = {k: 0 for k in fields}
        cmp_n = 0
        for _, r in hdf.iterrows():
            t = truth.get(r['file'])
            if not t:
                continue
            cmp_n += 1
            for k in fields:
                tv = t.get(k)
                ev = r.get(k)
                if k == 'total':
                    try:
                        same = tv is not None and ev is not None and abs(float(tv) - float(ev)) < 0.005
                    except Exception:
                        same = False
                else:
                    same = (str(tv).strip() == str(ev).strip())
                if same:
                    ok[k] += 1
        stat['对账单数'] = cmp_n
        stat['字段准确率'] = {k: '%d/%d = %.2f%%' % (ok[k], cmp_n, 100.0 * ok[k] / max(1, cmp_n)) for k in fields}
        stat['总体准确率'] = '%.2f%%' % (100.0 * sum(ok.values()) / max(1, cmp_n * len(fields)))

    dt = time.time() - t0
    stat['耗时秒'] = round(dt, 2)
    stat['每页毫秒'] = round(dt * 1000 / max(1, pages), 1)
    stat['每单毫秒'] = round(dt * 1000 / max(1, len(hdf)), 1)
    stat['输出字节'] = os.path.getsize(a.out)
    json.dump(stat, open(os.path.splitext(a.out)[0] + '_stat.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)

    print('\n--- 结果 ---')
    for k, v in stat.items():
        print('  %-10s %s' % (k, v))
    print('  out:', a.out)

    if a.html:
        tmp = os.path.splitext(a.out)[0] + '_headers.csv'
        hdf.to_csv(tmp, index=False, encoding='utf-8-sig')
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import importlib.util
        spec = importlib.util.spec_from_file_location('r181', os.path.join(
            os.path.dirname(os.path.abspath(__file__)), 'r181_html_report.py'))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        sys.argv = ['r181_html_report.py', tmp, a.html, '--title', 'PDF 批量抽取结果（r184）',
                    '--group', 'vendor', '--total', 'total']
        mod.main()
        print('  html:', a.html)


if __name__ == '__main__':
    main()
