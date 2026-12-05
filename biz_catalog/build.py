import json, os, html
import subprocess
S=os.path.dirname(os.path.abspath(__file__)); B=os.path.dirname(S)
def r100(v): return int(round(v/100.0)*100)
def tiers(cny):
    c=cny*320; return [r100(c/(1-m)) for m in (.35,.30,.25)]
def mk(src,name,w=560):
    if not src or not os.path.exists(src): return None
    out=os.path.join(S,'img',name+'.jpg')
    subprocess.run(['convert',src+'[0]','-auto-orient','-background','white','-flatten','-resize',f'{w}x>','-strip','-quality','78',out],check=True)
    return 'img/'+name+'.jpg'
hp={x['model']:x for x in json.load(open(os.path.join(B,'big_xl/mapping.json'))) if str(x.get('model','')).startswith(('YLNT','YNNT','DSNT'))}
KO={'YLNT-021':'리락쿠마 핫팩 A','YLNT-022':'리락쿠마 핫팩 B','YLNT-023':'리락쿠마 핫팩 C','YLNT-025':'리락쿠마 모양 핫팩 A','YLNT-044':'리락쿠마 모양 핫팩 B',
'YNNT-083':'산리오 모양 핫팩 · 쿠로미','YNNT-084':'산리오 모양 핫팩 · 마이멜로디','YNNT-085':'산리오 모양 핫팩 · 시나모롤','YNNT-086':'산리오 모양 핫팩 · 헬로키티 퍼플','YNNT-087':'산리오 모양 핫팩 · 헬로키티 핑크','YNNT-088':'산리오 모양 핫팩 · 헬로키티 그린','YNNT-089':'산리오 모양 핫팩 · 헬로키티 핑크 2','YNNT-090':'산리오 핫팩 · 헬로키티 레드블루','YNNT-091':'산리오 모양 핫팩 · 헬로키티 블루','YNNT-092':'산리오 손난로 · 헬로키티 핑크','YNNT-093':'산리오 핫팩 · 헬로키티 핑크','YNNT-103':'산리오 모양 핫팩 · 헬로키티 블루 2','YNNT-104':'산리오 모양 핫팩 · 헬로키티 핑크 3',
'DSNT-D312':'동방초본 핫팩 A','DSNT-D313':'동방초본 핫팩 B','DSNT-D314':'동방초본 핫팩 C','DSNT-D315':'동방초본 핫팩 D'}
def hrow(m):
    x=hp[m]; img=x['images'][0]
    pack='10매입 · 1박스 50팩' if m=='YNNT-092' else '10매입 · 1박스 40팩'
    spec='손발용 손난로 (매수 확인 중)' if m=='YNNT-092' else '붙이는 핫팩'
    if m=='YNNT-092': pack='1박스 50팩'
    bc=x.get('barcode') if x.get('barcode_ean13_checkdigit_ok',True) else None
    return dict(model=m,name=KO[m],spec=spec,pack=pack,cny=float(x['price']),barcode=bc,img=mk(img.get('local'),m))
groups=[]
groups.append(('산리오 핫팩','헬로키티 · 쿠로미 · 마이멜로디 · 시나모롤. 캐릭터 모양 파우치와 일반 파우치 두 가지.','hot',[hrow(m) for m in ['YNNT-083','YNNT-084','YNNT-085','YNNT-086','YNNT-087','YNNT-088','YNNT-089','YNNT-091','YNNT-103','YNNT-104','YNNT-090','YNNT-093','YNNT-092']]))
groups.append(('리락쿠마 핫팩','일반 파우치 3종과 캐릭터 모양 파우치 2종.','hot',[hrow(m) for m in ['YLNT-021','YLNT-022','YLNT-023','YLNT-025','YLNT-044']]))
groups.append(('동방초본 핫팩','캐릭터 없는 허브 콘셉트 디자인. 가격대가 가장 낮은 라인.','hot',[hrow(m) for m in ['DSNT-D312','DSNT-D313','DSNT-D314','DSNT-D315']]))
E=B+'/xl_out/eyemask/'
eye=[('KYZQ-270','산리오 스팀 아이마스크 · 헬로키티 애플블루',4.5,'6978532372701','image3.jpeg'),('KYZQ-269','산리오 스팀 아이마스크 · 헬로키티 핑크블루',4.5,'6978532372695','image4.jpeg'),('KYZQ-265','산리오 스팀 아이마스크 · 시나모롤',4.5,'6978532372657','image5.jpeg'),('KYZQ-266','산리오 스팀 아이마스크 · 쿠로미',4.5,'6978532372664','image6.jpeg'),('KYZQ-286','산리오 스팀 아이마스크 · 마이멜로디',4.5,'6978532372862','image7.jpeg'),('KYZQ-267','산리오 스팀 아이마스크 · 한교동',4.5,'6978532372671','image8.jpeg'),('KYZQ-367','산리오 스팀 아이마스크 · 헬로키티 레드블루',4.5,'6978532373678',None),('CZQ-138','카카 베이킹 스팀 아이마스크',4.1,'6977370241385','image1.png'),('CZQ-140','닥스훈트 스팀 아이마스크',4.1,'6977370241408','image2.png')]
groups.append(('스팀 아이마스크','개봉하면 따뜻해지는 일회용 온열 아이마스크. 5매입 소박스 단위.','eye',[dict(model=m,name=n,spec='온열 아이마스크',pack='5매입 · 1박스 144팩',cny=c,barcode=b,img=mk(E+f,m) if f else None) for m,n,c,b,f in eye]))
T=B+'/xl_out/towel/'
groups.append(('짱구 담요','주문 생산 품목. 도안 선택 가능.','blanket',[dict(model='MT-22022',name='짱구 단면 담요',spec='100 × 150 cm',pack='주문 생산 · 최소 1,000장',cny=25.5,barcode=None,img=mk(T+'image4.png','MT-22022'))]))
n=sum(len(g[3]) for g in groups)
def card(p):
    t=tiers(p['cny'])
    im=f'<img src="{p["img"]}" alt="{html.escape(p["name"])} 공급처 제공 이미지" loading="lazy">' if p['img'] else '<div class="noimg">이미지 준비 중</div>'
    bc=f'<dt>바코드</dt><dd class="num">{p["barcode"]}</dd>' if p['barcode'] else ''
    return f'''<article class="card"><div class="shot">{im}</div><div class="body"><p class="model">{p["model"]}</p><h3>{html.escape(p["name"])}</h3>
<dl class="spec"><dt>규격</dt><dd>{p["spec"]}</dd><dt>포장</dt><dd>{p["pack"]}</dd>{bc}</dl>
<table class="price"><thead><tr><th>1~4박스</th><th>5~9박스</th><th>10박스 이상</th></tr></thead><tbody><tr><td>{t[0]:,}원</td><td>{t[1]:,}원</td><td>{t[2]:,}원</td></tr></tbody></table></div></article>'''
secs=''.join(f'<section class="group" id="g{i}"><header><h2>{g[0]}</h2><p>{g[1]}</p><span class="count">{len(g[3])}종</span></header><div class="grid">{"".join(card(p) for p in g[3])}</div></section>' for i,g in enumerate(groups))
nav=''.join(f'<a href="#g{i}">{g[0]}</a>' for i,g in enumerate(groups))
page=open(os.path.join(S,'head.html'),encoding='utf-8').read().replace('{{N}}',str(n)).replace('{{NAV}}',nav).replace('{{SECTIONS}}',secs)
open(os.path.join(S,'index.html'),'w',encoding='utf-8').write(page)
print(n, sum(os.path.getsize(os.path.join(S,'img',f)) for f in os.listdir(os.path.join(S,'img')))//1024,'KB', len(os.listdir(os.path.join(S,'img'))),'imgs')
