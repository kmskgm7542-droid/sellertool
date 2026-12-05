import json, os, html
import subprocess
S=os.path.dirname(os.path.abspath(__file__)); B=os.path.dirname(S)
def r100(v): return int(round(v/100.0)*100)
def tiers(cny):
    c=cny*320; return [r100(c/(1-m)) for m in (.35,.30,.25)]
def mk(src,name,w=560):
    if not src or not os.path.exists(src): return None
    out=os.path.join(S,'img',name+'.jpg')
    subprocess.run(['convert',src+'[0]','-auto-orient','-background','white','-flatten','-resize',f'{w}x>','-strip','-quality','78',out],capture_output=True)
    if not os.path.exists(out) or os.path.getsize(out)<500: return None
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

N=B+'/b2/'
def bb(model,name,spec,pack,cny,src,fit=False):
    return dict(model=model,name=name,spec=spec,pack=pack,cny=cny,barcode=None,img=mk(N+src,'b_'+model.replace('~','-')) if src else None,fit=fit)
groups.append(('짱구 블라인드박스','어떤 디자인이 나올지 모르는 랜덤 상품. 가격은 1개 기준.','blind',[
 bb('AB-67001','짱구 인형뽑기 냉장고 자석 블라인드박스','랜덤 6종','1박스 144개',23,'c20.jpg'),
 bb('MHT220015','짱구 기상세계 키링 파우치 블라인드박스','랜덤 · 키링 파우치','6개입 상자 · 1박스 72개',29.94,None),
 bb('MHT220005','짱구 기상세계 봉제 블라인드박스','랜덤 · 봉제 인형','6개입 상자 · 1박스 72개',41.4,None),
 bb('SC-DWARF','짱구 난쟁이동화 폰 스트랩 블라인드박스','랜덤 · 폰 스트랩','6개입 상자 · 1박스 96개',23.94,'n4.jpg')]))
groups.append(('리락쿠마 블라인드박스','키링과 냉장고 자석 랜덤 상품. 가격은 1개 기준.','blind',[
 bb('AB-22104','리락쿠마 이지라이프 키링 블라인드박스','랜덤 · 피규어 키링','1박스 144개',12.5,'c22.jpg'),
 bb('AB-22106','리락쿠마 동화 옷장 키링 블라인드박스','랜덤 · 피규어 키링','1박스 144개',24,'c23.jpg'),
 bb('AB-22102','리락쿠마 인형뽑기 냉장고 자석 블라인드박스','랜덤 · 냉장고 자석','1박스 144개',24,'n21.jpg')]))
groups.append(('키링','디자인을 골라 주문하는 키링. 가격은 1개 기준.','key',[
 bb('WUT005~008','리락쿠마 참 키링','4종 · 약 8 × 5 cm','1박스 120개',5.4,'c5.jpg',True),
 bb('WUT015~020','리락쿠마 아기옷 키링','6종 · 약 6.8 × 5 cm','1박스 120개',16.44,'c6.jpg',True),
 bb('KB-MAG','브런치브라더 자석 키링','자석으로 붙는 2개 세트형','포장 단위 확인 중',4.8,'c1.jpg',True)]))

def nn(n,model,name,spec,pack,cny):
    src=N+f'n{n}.jpg'
    return dict(model=model,name=name,spec=spec,pack=pack,cny=cny,barcode=None,img=mk(src,f'n{n}') if os.path.exists(src) else None,fit=True)
groups[-1][3].append(nn(2,'CRK0007','리락쿠마 유유자적 미니 피규어','화면·컵에 걸치는 미니 피규어','12개 진열상자 · 1박스 72개',8.3))
for g in groups:
    if g[0]=='짱구 담요':
        g[3].append(nn(66,'MT-22005','짱구 양면 담요','100 × 160 cm · 2겹','주문 생산 · 최소 700장',38))
        g[3].append(nn(67,'MT-XMAS','짱구 크리스마스 쿠션 + 담요 세트','담요 100 × 140 cm','주문 생산 · 최소 500세트',42))
groups.append(('방한 소품','치이카와 모자 · 목도리 · 귀마개. 주문 생산 품목.','winter',[
 nn(48,'CK-HAT','치이카와 모자','종류·색상별 주문','최소 각 500개',38.8),
 nn(49,'CK-MUF','치이카와 목도리','종류·색상별 주문','최소 각 500개',18.8),
 nn(50,'CK-EAR','치이카와 귀마개','종류·색상별 주문','최소 각 500개',17.3)]))
groups.append(('전기 온열 물주머니','충전식 온열 물주머니. 전기용품 인증 대상.','bottle',[
 nn(45,'S6012','산리오 전기 온열 물주머니','3000 ml','1박스 48개',22.8),
 nn(87,'S9591','전기 온열 물주머니 · 손 넣는 형','커버 포함','1박스 20개',26.9),
 nn(88,'S9592','전기 온열 물주머니','커버 포함','1박스 20개',23.9),
 nn(89,'S9600','전기 온열 물주머니 · 하운드투스','커버 포함','1박스 20개',24.9),
 nn(90,'S9601','전기 온열 물주머니 · 브라운','커버 포함','1박스 20개',24.9),
 nn(91,'S9613','전기 온열 물주머니 · 브라운 손 넣는 형','커버 포함','1박스 20개',26.2)]))
groups.append(('시계 · 스탠드 · 전자 소품','건전지나 전자부품이 들어가는 소품.','elec',[
 nn(8,'XZ-50432','마이멜로디 타이머 알람시계','AAA 건전지 사용','8개 중박스 · 1박스 256개',11.97),
 nn(9,'XZ-50412','산리오 미니 스탠드 서프라이즈박스','랜덤 미니 스탠드','1박스 240개',10.48),
 nn(10,'XZ-50162','산리오 구름 미니 스탠드','미니 스탠드','16개 상자 · 1박스 256개',9.69),
 nn(11,'XZ-60702','헬로키티 구름 미니 스탠드','버튼전지 포함','16개 상자 · 1박스 256개',None),
 nn(3,'MHT180001','리락쿠마 손목시계','손목시계','9개 중포장 · 1박스 144개',29.94),
 nn(17,'MHT040034','리락쿠마 식빵 야간등 냉장고 자석','야간등 겸 냉장고 자석','6개 중포장 · 1박스 144개',17.94),
 nn(7,'WUT011~014','리락쿠마 딸기차 태양광 피규어','4종 · 높이 약 10 cm','4개 진열상자 · 1박스 96개',27.44),
 nn(16,'K841019 · K841057','헬로키티 계산기','스티커 증정','1박스 108개',None),
 nn(14,'JT-104259 · JT-104266','헬로키티 도트 스탠드 연필꽂이','레드 · 화이트','색상별 1박스 72개',None)]))
groups.append(('문구 · 수납','수납함, 주얼리 박스, 연필꽂이.','desk',[
 nn(59,'SLOSN','산리오 수납함 대형','OPP 개별 포장','1박스 10개',30.8),
 nn(60,'SLOSN-S','산리오 수납함 소형','상자 포장','소량 주문 가능',28.8),
 nn(76,'LBXXSN-6466~6468','짱구 주얼리 박스 대형','퍼플 · 화이트 · 그린','1박스 10개',30.8),
 nn(106,'LBXXSN-S','짱구 수납함 · 주얼리 박스 소형','소형 케이스','확인 중',None),
 nn(12,'JT-104261','헬로키티 2칸 수납 연필꽂이','2칸 수납','1박스 48개',None),
 nn(13,'JT-104260','헬로키티 도트 하트 수납 연필꽂이','하트형 수납','1박스 72개',None),
 nn(15,'JT-104228','헬로키티 밀크캔디 다용도 문구 수납함','다용도 수납','1박스 36개',None),
 nn(107,'RK-STK','리락쿠마 스티커 시트','미니 스티커 등 3종','확인 중',None)]))
groups.append(('차량용품 · 방향제','차량 거치대, 장식, 방향제.','car',[
 nn(24,'SR-CAR-01','산리오 차량용 스크린 휴대폰 거치대','화면형 거치대','1박스 100개',35),
 nn(26,'KT428 외','산리오 차량 스크린 장식','대시보드 장식','1박스 100개',25),
 nn(29,'SR-CAR-03','산리오 주차번호판','주차 번호 알림판','1박스 100개',19),
 nn(25,'SR-AIR-01','산리오 흔들 자동차 방향제','흔들리는 자동차 모양','1박스 100개',25),
 nn(110,'SR-AIR-02','산리오 태양광 흔들 방향제','태양광으로 흔들림','1박스 100개',24),
 nn(27,'SR-AIR-03','산리오 파일럿 차량 방향제','파일럿 모양','1박스 100개',None),
 nn(28,'SR-AIR-04','산리오 송풍구 차량 방향제','송풍구 장착형','1박스 100개',None),
 nn(111,'RK-AIR-01','리락쿠마 차량 방향제 프로펠러형','프로펠러 모양','1박스 100개',None)]))
groups.append(('가방 · 파우치','기프트박스, 토트백, 백팩, 파우치.','bag',[
 nn(30,'ZJ-380','리락쿠마 캐리어 기프트박스','캐리어 모양','1박스 10개 · 최소 10박스',29),
 nn(31,'ZJ-378','리락쿠마 캐리어 기프트박스 · 연브라운/핑크','캐리어 모양 2색','1박스 10개 · 최소 10박스',29),
 nn(32,'ZJ-377','리락쿠마 곰얼굴형 캐리어 기프트박스','곰 얼굴 모양','1박스 10개',39),
 nn(51,'KT-BAG3','헬로키티 손잡이 가방 3종','스트라이프 · 도트 · 체크','10개 묶음 · 1박스 200개',9.5),
 nn(52,'SR-POUCH','산리오 체크 미니 파우치 · 동전지갑','쿠로미 · 헬로키티','12개 묶음 · 1박스 288개',12.8),
 nn(58,'KT-COIN','헬로키티 미니 토트 동전지갑','6종 · 상자 포함','종류별 최소 1,000개',13.8),
 nn(54,'SR-KEYPOUCH','산리오 미니 파우치 키링','파우치형 키링','디자인·색상별 최소 1,000개',19.5),
 nn(53,'SR-COOL','산리오 블루 보냉백형 가방','보냉백 형태','소량 재고',23.8),
 nn(55,'KT-LEO-T','헬로키티 레오파드 토트백','토트백','최소 1,000개 · 납기 40일',38.8),
 nn(56,'KT-LEO-S','헬로키티 레오파드 숄더백','숄더백','현물',36.8),
 nn(64,'F00091-01','미피 블루 백팩','백팩','현물',35),
 nn(65,'F00100-03','미피 핑크 백팩','백팩','최소 1,000개',35),
 nn(101,'KT-BP','헬로키티 핑크 도트 백팩','체크 배색 백팩','확인 중',None),
 nn(102,'CN-LUNCH','시나모롤 보냉 도시락 가방','보냉 도시락 가방','재입고 확인 중',None),
 nn(103,'KT-SILVER','헬로키티 실버 토트백','토트백','현물',None),
 nn(104,'EJ2601-1~6','산리오 이어폰 케이스','체크무늬 6종','확인 중',None),
 nn(109,'BR-FUR','브라운 곰 퍼 토트백','퍼 소재 토트백','확인 중',None)]))
groups.append(('네일','붙이는 네일 세트.','nail',[
 nn(33,'SR-NAIL-A','헬로키티 붙이는 네일 세트 · 사과 모양 팩','붙이는 네일','12개 묶음 · 1박스 384개',6.9),
 nn(108,'SR-NAIL-B','산리오 붙이는 네일 박스 세트 4종','헬로키티 2종 · 마이멜로디 · 쿠로미','확인 중',None)]))
groups.append(('가격 확인 중인 품목','공급처에 가격과 수량을 확인하고 있는 품목입니다.','tbd',[
 nn(62,'SC-STRAP','짱구 핸드폰 고리','기존 디자인 단종 안내','대체 디자인 확인 중',None),
 nn(112,'SC-KEY8','짱구 키링 · 봉제 걸이류 8종','키링 · 봉제 걸이','확인 중',None),
 nn(105,'CK-CAP','치이카와 버킷햇 · 볼캡 · 비니','모자류','확인 중',None),
 nn(96,'CK-FIG','치이카와 피규어 · 블라인드박스류','피규어 · 블라인드박스','확인 중',None),
 nn(97,'SR-KEYWALL','산리오 등 캐릭터 키링 · 참','키링 · 참 여러 종','확인 중',None),
 nn(95,'DS-RUBBER','디즈니 소프트 러버 참 · 키링류','소프트 러버 소품','확인 중',None),
 nn(99,'UMB','짱구 · 헬로키티 캐릭터 우산','우산','확인 중',None),
 nn(92,'FAN-KT','헬로키티 핸디 미니 선풍기','손잡이형 선풍기','확인 중',None),
 nn(93,'FAN-BR','브라운 곰 캐릭터 핸디 미니 선풍기','손잡이형 · 탁상형','확인 중',None),
 nn(94,'FAN-WB','화이트 · 블루 핸디 미니 선풍기','손잡이형 선풍기','확인 중',None),
 nn(63,'SR-BOX14','산리오 수납함 소형 · 대형 14종','14인치 포함 14종','디자인별 최소 10개',None),
 nn(100,'GLOVE','겨울 장갑','자료 수령 예정','확인 중',None)]))
n=sum(len(g[3]) for g in groups)
def card(p):
    t=tiers(p['cny']) if p['cny'] else None
    im=f'<img src="{p["img"]}" alt="{html.escape(p["name"])} 공급처 제공 이미지" loading="lazy">' if p['img'] else '<div class="noimg">이미지 준비 중</div>'
    pr=f'<table class="price"><thead><tr><th>1~4박스</th><th>5~9박스</th><th>10박스 이상</th></tr></thead><tbody><tr><td>{t[0]:,}원</td><td>{t[1]:,}원</td><td>{t[2]:,}원</td></tr></tbody></table>' if t else '<p class="ask">가격 확인 중</p>'
    bc=f'<dt>바코드</dt><dd class="num">{p["barcode"]}</dd>' if p['barcode'] else ''
    return f'''<article class="card"><div class="shot{' fit' if p.get('fit') else ''}">{im}</div><div class="body"><p class="model">{p["model"]}</p><h3>{html.escape(p["name"])}</h3>
<dl class="spec"><dt>규격</dt><dd>{p["spec"]}</dd><dt>포장</dt><dd>{p["pack"]}</dd>{bc}</dl>
{pr}</div></article>'''
secs=''.join(f'<section class="group" id="g{i}"><header><h2>{g[0]}</h2><p>{g[1]}</p><span class="count">{len(g[3])}종</span></header><div class="grid">{"".join(card(p) for p in g[3])}</div></section>' for i,g in enumerate(groups))
nav=''.join(f'<a href="#g{i}">{g[0]}</a>' for i,g in enumerate(groups))
page=open(os.path.join(S,'head.html'),encoding='utf-8').read().replace('{{N}}',str(n)).replace('{{NAV}}',nav).replace('{{SECTIONS}}',secs)
open(os.path.join(S,'index.html'),'w',encoding='utf-8').write(page)
print(n, sum(os.path.getsize(os.path.join(S,'img',f)) for f in os.listdir(os.path.join(S,'img')))//1024,'KB', len(os.listdir(os.path.join(S,'img'))),'imgs')
