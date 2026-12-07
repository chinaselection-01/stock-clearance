#!/usr/bin/env python3
# 上传 49 张库存图到 Supabase listing-images，并逐张调 DeepSeek 视觉识别
import base64, json, time, os, sys, urllib.request

URL = 'https://qraplgjkmtyhxymgtpvw.supabase.co'
KEY = 'sb_publishable_rrYZ48rGgNaXmEnOLD0Y2g_LCAUjFBZ'
DS_KEY = 'sk-baab82d0276347f2b0076d38260e456c'
DS_URL = 'https://api.deepseek.com/chat/completions'
MODEL = 'deepseek-v4-flash-vision-exp'

FILES = [
"34dad4a05178177ff4875c97a21f8704.jpg","ef8daccd954c839543e44305f3de8612.jpg","34f89c4fff5e5487d3c3b878ea6e56bb.jpg",
"9961e017bfd96cb5976897eeb5dd00aa.jpg","243f5dd5afd150b5467fe47b59fc81e8.jpg","2b49c60b0d969ec1aee379d170aeddd9.jpg",
"cc03b393bfe6fdd2c70a35ba4d3a570f.jpg","32ff62ccd725eff641e130c0f9b68074.jpg","9e29bdb1edd8e3477488162a16211bc7.jpg",
"a41ab37814dc22f1d18e0ed33a04d10b.jpg","b00d80fb1433044232de14f1f4c42967.jpg","d18c33029992d1665384ee183324aea8.jpg",
"68b9ac32e432b4fe9a9cf151a1066da4.jpg","f6018e3abf061e9671ffda89598c392b.jpg","a0729c1ac6ee5478789b270fd2a67b0b.jpg",
"af975498cb92489f7186219ad7271c20.jpg","cbfe4f3fc2240e3f9c60218f00b2c6a7.jpg","64e6e6e1f0e4dc0a6864497d753d0acf.jpg",
"ba1f3511b8fa81fe9205453e45559865.jpg","9a723436404c486b060f8d7da6993e00.jpg","c2b4fad6dd8f400b3a30560db7889aeb.jpg",
"e85e8124758b961b9b19a8fe73ddfad6.jpg","e93318255a37deec50be177098e7b1fe.jpg","615144021ae79cacf63d02d19be5d914.jpg",
"8ed30a1b8a0bd51bc58e364a3a78d1a1.jpg","3cbdf0330fbdc088e8d011bd206d4ec5.jpg","b21ae3e4c1ae48f61fb586b8b94d1391.jpg",
"30db32f2b66cded1fd5f9fefb751d04c.jpg","f92026937aa54f10b9ed94179eb3a26d.jpg","f72ed6d0bd00a1dda916880e7250f45c.jpg",
"68bf26ac8130307a3ff01c7b7db6ff1f.jpg","14defe0c6f4916777e706ba051257977.jpg","602bc1309891d487fbb8dcf04f3fcf26.jpg",
"077cbebb2ff27687892e90fc546afb62.jpg","f8fdfdb7d51ba65659f0d92c4249a1d6.jpg","6b918cb6e5e24ea9fae546557d021c6a.jpg",
"8ba0693a4d540026129823cfbe5dd2c1.jpg","fd48eeabc903d27ab677dae6f4897543.jpg","7ca6e432a6bcd60e7d05fbac0f912a26.jpg",
"2104777b70d4ca9a9b7bad0a47d3400a.jpg","85ae87ae372f609822a45536e7863e70.jpg","1915708d0f73a1218836c86fa511862f.jpg",
"d088416f96dc49f4204daf82c4fe2096.jpg","cab7b7b8b403bf97d1be8adb2585b4ba.jpg","f149a6ffce796f56bf13efc606afa872.jpg",
"4156860fa9160b51070ed67dad122677.jpg","6dfb84512bab9cf234906d205e731825.jpg","8d627a156e3f698e60c2bb478cca904b.jpg",
"982d35db7edb2b4b24c334204692c8a6.jpg",
]

PROMPT = '''你是外贸库存商品识别助手。这张图是仓库库存实拍。只输出 JSON（不要 markdown）：
{"brand":"品牌(如:哈尔斯HAERS/雄泰SHINETIME/泰福高TAFUCO/富光/先行CENSUN/嘉宝/物生物/无品牌)",
"type":"品类(如:弹跳盖保温杯/保温壶/焖烧罐/儿童吸管杯/儿童保温杯/运动水壶/粘钩)",
"title_cn":"简短中文标题(品牌+品类+容量+关键特征)",
"title_en":"short English title",
"capacity":"容量,从包装盒或杯身读(如'420ml'),看不见给''",
"colors":"图中可见颜色,逗号分隔",
"qty_hint":"图中出现的数量信息(手写如'2100个'、纸箱如'40只装'/'36只'),没有给''",
"desc":"一句话卖点(材质304/内外304/轻量等)"}'''

def upload(idx, fn):
    path = f'KC{idx:03d}.jpg'
    # 已存在则跳过（HEAD 探测）
    try:
        urllib.request.urlopen(f'{URL}/storage/v1/object/public/listing-images/{path}', timeout=15)
        return f'https://qraplgjkmtyhxymgtpvw.supabase.co/storage/v1/object/public/listing-images/{path}'
    except Exception:
        pass
    img = open(os.path.join('stock_imgs', fn), 'rb').read()
    rq = urllib.request.Request(f'{URL}/storage/v1/object/listing-images/{path}', data=img, method='POST')
    rq.add_header('apikey', KEY); rq.add_header('Authorization', 'Bearer ' + KEY)
    rq.add_header('Content-Type', 'image/jpeg')
    urllib.request.urlopen(rq, timeout=60)
    return f'{URL}/storage/v1/object/public/listing-images/{path}'

def identify(fn, tries=3):
    b64 = base64.b64encode(open(os.path.join('stock_imgs', fn), 'rb').read()).decode()
    body = json.dumps({'model': MODEL, 'temperature': 0.2, 'max_tokens': 600,
        'messages': [{'role': 'user', 'content': [
            {'type': 'text', 'text': PROMPT},
            {'type': 'image_url', 'image_url': {'url': f'data:image/jpeg;base64,{b64}', 'detail': 'low'}}]}]}).encode()
    for t in range(tries):
        try:
            rq = urllib.request.Request(DS_URL, data=body, method='POST')
            rq.add_header('Content-Type', 'application/json'); rq.add_header('Authorization', 'Bearer ' + DS_KEY)
            r = json.loads(urllib.request.urlopen(rq, timeout=90).read().decode())
            txt = r['choices'][0]['message']['content'].strip()
            txt = txt.replace('```json','').replace('```','').strip()
            a, b = txt.find('{'), txt.rfind('}')
            return json.loads(txt[a:b+1])
        except Exception as e:
            if t == tries - 1:
                return {'error': str(e)[:200]}
            time.sleep(2)

def main():
    results = []
    for i, fn in enumerate(FILES, 1):
        rid = f'KC{i:03d}'
        try:
            img_url = upload(i, fn)
        except Exception as e:
            img_url = None
            print(rid, 'UPLOAD FAIL', str(e)[:120], flush=True)
        info = identify(fn)
        results.append({'id': rid, 'file': fn, 'img': img_url, 'info': info})
        ok = 'ERR' if 'error' in info else 'OK'
        print(rid, ok, info.get('title_cn', info.get('error', ''))[:60], flush=True)
        time.sleep(0.5)
    json.dump(results, open('_stock_identify.json', 'w'), ensure_ascii=False, indent=1)
    print('DONE', len(results), flush=True)

if __name__ == '__main__':
    main()
