#!/usr/bin/env python3
# 补跑 _stock_identify.json 中识别失败的条目
import base64, json, time, os, urllib.request

DS_KEY = 'sk-baab82d0276347f2b0076d38260e456c'
DS_URL = 'https://api.deepseek.com/chat/completions'
MODEL = 'deepseek-v4-flash-vision-exp'

PROMPT = '''你是外贸库存商品识别助手。这张图是仓库库存实拍。只输出 JSON（不要 markdown）：
{"brand":"品牌(如:哈尔斯HAERS/雄泰SHINETIME/泰福高TAFUCO/富光/先行CENSUN/嘉宝/物生物/无品牌)",
"type":"品类(如:弹跳盖保温杯/保温壶/焖烧罐/儿童吸管杯/儿童保温杯/运动水壶/粘钩)",
"title_cn":"简短中文标题(品牌+品类+容量+关键特征)",
"title_en":"short English title",
"capacity":"容量,从包装盒或杯身读(如'420ml'),看不见给''",
"colors":"图中可见颜色,逗号分隔",
"qty_hint":"图中出现的数量信息(手写如'2100个'、纸箱如'40只装'/'36只'),没有给''",
"desc":"一句话卖点(材质304/内外304/轻量等)"}'''

def identify(fn, tries=4):
    b64 = base64.b64encode(open(os.path.join('stock_imgs', fn), 'rb').read()).decode()
    body = json.dumps({'model': MODEL, 'temperature': 0.2, 'max_tokens': 2000,
        'messages': [{'role': 'user', 'content': [
            {'type': 'text', 'text': PROMPT},
            {'type': 'image_url', 'image_url': {'url': f'data:image/jpeg;base64,{b64}', 'detail': 'low'}}]}]}).encode()
    for t in range(tries):
        try:
            rq = urllib.request.Request(DS_URL, data=body, method='POST')
            rq.add_header('Content-Type', 'application/json'); rq.add_header('Authorization', 'Bearer ' + DS_KEY)
            r = json.loads(urllib.request.urlopen(rq, timeout=120).read().decode())
            txt = r['choices'][0]['message']['content'].strip()
            txt = txt.replace('```json','').replace('```','').strip()
            a, b = txt.find('{'), txt.rfind('}')
            return json.loads(txt[a:b+1])
        except Exception as e:
            if t == tries - 1:
                return {'error': str(e)[:200]}
            time.sleep(4)

def main():
    results = json.load(open('_stock_identify.json'))
    fixed = 0
    for r in results:
        if 'error' in r.get('info', {}):
            new = identify(r['file'])
            if 'error' not in new:
                r['info'] = new; fixed += 1
                print(r['id'], 'FIXED', new.get('title_cn', '')[:50], flush=True)
            else:
                print(r['id'], 'STILL ERR', new['error'][:80], flush=True)
            time.sleep(1.5)
    json.dump(results, open('_stock_identify.json', 'w'), ensure_ascii=False, indent=1)
    errs = sum(1 for r in results if 'error' in r.get('info', {}))
    print(f'DONE fixed={fixed} remaining_err={errs}', flush=True)

if __name__ == '__main__':
    main()
